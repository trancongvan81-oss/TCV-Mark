/**
 * TCV Mark 1.1 — Code.gs phía server cho tính năng Sao lưu online.
 *
 * CÁCH DÙNG (thầy/cô tự làm một lần, khoảng 5 phút):
 *  1) Mở Google Drive → Mới → Thêm → Google Apps Script.
 *  2) Xoá hết nội dung mặc định, dán toàn bộ file này vào, bấm Lưu.
 *  3) ĐỔI MẬT KHẨU: tìm dòng TOKEN_MAC_DINH bên dưới, đổi 'tcvmark123'
 *     thành mật khẩu riêng của thầy/cô (chữ + số, không dấu, không khoảng trắng).
 *  4) Deploy → New deployment → loại Web app → Execute as: Me →
 *     Who has access: Anyone → Deploy → sao chép địa chỉ kết thúc bằng /exec.
 *  5) Mở app TCV Mark → trang chủ → nút "Sao lưu online" → dán địa chỉ
 *     /exec + mật khẩu vừa đặt → Kết nối và đồng bộ ngay.
 *
 * LƯU Ý BẢO MẬT: ai có địa chỉ /exec và mật khẩu đều xem/sửa được dữ liệu.
 * Giữ kín như mật khẩu, không gửi cho người khác. Dữ liệu nằm trên
 * Google Sheet/Drive của chính thầy/cô, không qua máy chủ của tác giả.
 *
 * DỮ LIỆU LƯU Ở ĐÂU:
 *  - Spreadsheet "TCV Mark - Dữ liệu đồng bộ" (tự tạo lần đầu): sheet ẩn
 *    TCV_DATA ô A1 chứa toàn bộ JSON {lists, results}, ô B1 chứa hash;
 *    mỗi đợt chấm có thêm 1 sheet bảng dễ đọc (tên = tên đợt).
 *  - Thư mục Drive "TCV Mark - Ảnh bài thi": ảnh bài thi dạng <mã bài>.jpg.
 */

var TOKEN_MAC_DINH = 'tcvmark123'; // <-- ĐỔI MẬT KHẨU Ở ĐÂY trước khi Deploy

function doGet() {
  return ContentService.createTextOutput('TCV Mark Sync OK — dùng app TCV Mark 1.1 để đồng bộ.');
}

function getToken_() {
  var p = PropertiesService.getScriptProperties();
  var t = p.getProperty('TCV_SYNC_TOKEN');
  if (!t) {
    t = TOKEN_MAC_DINH;
    p.setProperty('TCV_SYNC_TOKEN', t);
  }
  return t;
}

function getSheet_() {
  var p = PropertiesService.getScriptProperties();
  var id = p.getProperty('TCV_SYNC_SHEET_ID');
  var ss = null;
  if (id) {
    try { ss = SpreadsheetApp.openById(id); } catch (e) { ss = null; }
  }
  if (!ss) {
    ss = SpreadsheetApp.create('TCV Mark - Dữ liệu đồng bộ');
    p.setProperty('TCV_SYNC_SHEET_ID', ss.getId());
  }
  return ss;
}

function getFolder_() {
  var p = PropertiesService.getScriptProperties();
  var id = p.getProperty('TCV_SYNC_IMG_FOLDER_ID');
  var f = null;
  if (id) {
    try { f = DriveApp.getFolderById(id); } catch (e) { f = null; }
  }
  if (!f) {
    f = DriveApp.createFolder('TCV Mark - Ảnh bài thi');
    p.setProperty('TCV_SYNC_IMG_FOLDER_ID', f.getId());
  }
  return f;
}

/* Tên sheet không chứa []:*?/\ và tối đa 100 ký tự. */
function sheetName_(name) {
  var s = String(name || 'Đợt chấm').replace(/[\[\]\:\*\?\/\\]/g, '-').replace(/^\s+|\s+$/g, '');
  if (!s) s = 'Đợt chấm';
  return s.slice(0, 100);
}

/* Ghi lại bảng từng đợt (ghi đè sheet cũ, không xoá sheet của đợt đã xoá). */
function writeTables_(ss, tables) {
  var used = {};
  tables.forEach(function (t) {
    var name = sheetName_(t.name);
    var base = name, n = 2;
    while (used[name]) {
      name = (base + ' (' + n + ')').slice(0, 100);
      n++;
    }
    used[name] = true;
    var rows = (t.rows || []).map(function (r) {
      return r.map(function (c) { return c == null ? '' : c; });
    });
    if (!rows.length) return;
    var maxLen = 0;
    rows.forEach(function (r) { if (r.length > maxLen) maxLen = r.length; });
    rows = rows.map(function (r) {
      while (r.length < maxLen) r.push('');
      return r;
    });
    var sh = ss.getSheetByName(name);
    if (!sh) sh = ss.insertSheet(name);
    sh.clear();
    sh.getRange(1, 1, rows.length, maxLen).setValues(rows);
  });
}

/* cyrb53 — cùng thuật toán băm với phía app, để so trùng nội dung khi load. */
function cyrb53_(str, seed) {
  seed = seed || 0;
  var h1 = 0xdeadbeef ^ seed, h2 = 0x41c6ce57 ^ seed;
  for (var i = 0, ch; i < str.length; i++) {
    ch = str.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 2654435761);
    h2 = Math.imul(h2 ^ ch, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507);
  h1 ^= Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507);
  h2 ^= Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return (h2 >>> 0).toString(16) + (h1 >>> 0).toString(16);
}

function doPost(e) {
  try {
    var body = JSON.parse(e.postData.contents || '{}');
    if (body.tok !== getToken_()) return out_({ ok: false, err: 'Sai mật khẩu' });
    var a = body.action;
    if (a === 'ping') return out_({ ok: true });
    var ss = getSheet_();
    var data = ss.getSheetByName('TCV_DATA');
    if (!data) {
      data = ss.insertSheet('TCV_DATA');
      data.hideSheet();
    }
    if (a === 'load') {
      var raw = data.getRange('A1').getValue();
      var hash = data.getRange('B1').getValue();
      if (body.hash && body.hash === hash) return out_({ ok: false, err: 'NOT_MODIFIED' });
      if (!raw) return out_({ ok: true, data: null });
      return out_({ ok: true, data: JSON.parse(raw) });
    }
    if (a === 'save') {
      var json = JSON.stringify(body.data || {});
      data.getRange('A1').setValue(json);
      data.getRange('B1').setValue(cyrb53_(json));
      writeTables_(ss, body.tables || []);
      return out_({ ok: true });
    }
    if (a === 'imgs') {
      var f = getFolder_();
      var ids = [];
      var files = f.getFiles();
      while (files.hasNext()) ids.push(files.next().getName().replace(/\.jpg$/i, ''));
      return out_({ ok: true, ids: ids });
    }
    if (a === 'putimg') {
      var blob = Utilities.newBlob(Utilities.base64Decode(body.data), 'image/jpeg', body.id + '.jpg');
      var fo = getFolder_();
      var ex = fo.getFilesByName(body.id + '.jpg');
      if (ex.hasNext()) {
        var old = ex.next();
        old.setContent(blob.getBytes());
      } else {
        fo.createFile(blob);
      }
      return out_({ ok: true });
    }
    if (a === 'getimg') {
      var fo2 = getFolder_();
      var ex2 = fo2.getFilesByName(body.id + '.jpg');
      if (!ex2.hasNext()) return out_({ ok: false, err: 'NOT_FOUND' });
      var b = ex2.next().getBlob();
      return out_({ ok: true, data: Utilities.base64Encode(b.getBytes()) });
    }
    return out_({ ok: false, err: 'UNKNOWN_ACTION' });
  } catch (err) {
    return out_({ ok: false, err: String((err && err.message) || err) });
  }
}

function out_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
