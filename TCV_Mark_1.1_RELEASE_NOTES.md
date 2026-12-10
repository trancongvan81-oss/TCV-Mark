# TCV Mark 1.1 — Ghi chú phát hành (bản chấm thử trên điện thoại)

Ngày build: 10/12/2026. Nền: TCV Mark 1.0 live (commit `b1c0c07`, 24/11/2026).

## Có gì mới

1. **Trang chủ** — mở app vào danh sách đợt chấm dạng thẻ (huy hiệu phiếu
   F/T/M/E, tên đợt, cấu trúc, số bài đã chấm/mã đề/thí sinh). Chạm thẻ để mở
   đợt (có bài → tab Chấm bài; đợt trống → tab Đáp án). Nút **+** góc dưới-phải
   tạo đợt mới (chọn phiếu, sao chép đáp án/danh sách từ đợt cùng phiếu).
   Đổi tên ngay trong thẻ; Xoá bấm 2 lần. Thanh đợt trong đợt có nút
   **‹ Trang chủ**; các nút Đợt mới/Đổi tên/Xoá đợt chỉ còn trên trang chủ.
2. **Sao lưu online (Drive)** — nút **☁ Sao lưu online** cuối trang chủ.
   Thầy/cô tự deploy Apps Script (file `Code.gs` kèm theo), nhập địa chỉ
   `/exec` + mật khẩu vào app là xong. Dữ liệu (đợt, đáp án, danh sách lớp,
   kết quả, ảnh bài thi tuỳ chọn) tự đồng bộ lên Google Sheet/Drive của
   thầy/cô; hai máy đồng bộ hai chiều; máy mới tải lại được. Xem
   `HUONG_DAN_CAI_DAT_SYNC.md`.

## Không đổi (giữ nguyên)

- Chấm điểm, fail-closed mã đề, PV, ngưỡng OMR, thang điểm, 6 tab, 4 mẫu
  phiếu, sao lưu/khôi phục JSON: **không đụng**. Đối chiếu diff với bản 1.0:
  80 dòng xoá / 581 dòng thêm, toàn bộ nằm trong vùng trang chủ + đồng bộ +
  tách hàm `createList` (luật tạo đợt giữ nguyên); không dòng nào chạm
  `pushResult`, `regradeList`, `gradeAll`, `mdCodeOk`, `detectCorners`,
  ngưỡng OMR hay PV.
- **Không lấy** ngưỡng OMR mới của 3.7 (cần đo riêng trên phiếu thật) và
  **không lấy** fix tên lớp "10/1" (chưa quyết) — hai mục này không có trong
  bản này.

## Kiểm thử (chạy trên máy kiểm chứng, 10/12/2026)

- Toàn bộ suite cũ: **260/260 PASS** (toggle 37, regression 14, total 18,
  import 10, bgd25 36, student-fields 26, failclosed 45, pv 30, livescan 22,
  edit 22).
- Test mới `tests/home-sync-test.js`: **38/38 PASS** (trang chủ 13, tạo đợt
  5, đổi tên/xoá 5, đồng bộ 15: bảng đúng cột TCV, đẩy kèm tables, kéo về,
  tombstone, sai mật khẩu, chưa kết nối).
- Tổng: **298/298 PASS.**
- Hai lỗi tìm được trong lúc test và đã sửa: (1) `SYNC` chưa khởi tạo khi
  `saveLists()` chạy lúc nạp trang → treo toàn bộ app; (2) nút + trên trang
  chủ chưa gắn sự kiện bấm; (3) trạng thái đồng bộ kẹt ở "Đang đồng bộ…"
  sau khi lỗi — cả ba đã sửa và test lại đạt.

## Cách chấm thử trên điện thoại (Owner)

1. Giải nén ZIP, mở `index.html` (hoặc đẩy lên GitHub Pages như bản 1.0 rồi
   mở link). Lưu ý: bản này chưa đẩy live — link live hiện tại vẫn là 1.0.
2. Kiểm trang chủ: đủ đợt, số liệu đúng, mở đợt đúng tab, tạo/đổi tên/xoá
   đợt đúng, nút ‹ Trang chủ hoạt động. Kiểm cả dark mode.
3. Chấm thử 1 phiếu thật (đặc biệt mã đề thiếu/không trùng — fail-closed
   phải chặn như cũ).
4. Đồng bộ (nếu đã cài Apps Script theo hướng dẫn): chấm trên máy này,
   tải lại trên máy khác, kiểm đủ đợt/đáp án/điểm; xoá 1 đợt rồi đồng bộ
   lại — đợt đã xoá không được kéo về.
5. Báo lỗi (nếu có) kèm ảnh chụp màn hình + mô tả bước làm.

## Đẩy live

Chỉ đẩy lên GitHub Pages sau khi Owner chấm thử đạt trên điện thoại thật.
