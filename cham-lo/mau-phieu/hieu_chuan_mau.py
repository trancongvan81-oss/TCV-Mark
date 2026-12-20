"""Hiệu chuẩn hình học mẫu phiếu từ PDF mẫu trắng (vector): trích tâm mọi ô
tô + ô vuông góc, xuất JSON mm để ve_bai_cham vẽ khoanh đúng vị trí.

Tổng quát hoá 20/12/2026 cho toàn bộ họ mẫu M.2025.* (UTEHY) + CV1239:
- Ô tô = hình tròn vector không tô nền, cạnh 7,5-11,5 pt, gần vuông
  (loại ô vuông góc đen, vạch tick, chữ tiêu đề).
- Gom ô theo khung hộp chữ nhật in sẵn trên phiếu (khung nhỏ nhất chứa ô);
  vòng số nhãn cạnh SBD/mã đề (CV1239) nằm ngoài khung nên tự bị loại.
- Phân loại khung theo cấu trúc: đầu phiếu (SBD/mã đề, lưới 10 hàng, y<200pt),
  Phần III (43 ô/câu), Phần II (lưới 4 hàng ý a-d), Phần I (lưới 4 cột A-D).
- Sức chứa n1/n2/n3 suy từ tên mẫu M.2025.<n1>.<n2>.<n3>; tổng số ô đếm
  được phải khớp đúng kỳ vọng, lệch là DỪNG báo lỗi, không đoán bừa.
- JSON kèm stamp_mm/stamp_style: vị trí + kiểu dấu điểm đã xử lí sẵn cho
  từng mẫu (box = hộp đỏ góc trên-trái cạnh tiêu đề; diem_box = ghi vào
  ô "Điểm" có sẵn như CV1239).

Chạy: python3 hieu_chuan_mau.py <pdf> <json> [n1 n2 n3]
Không truyền n1 n2 n3 thì suy từ tên file dạng ..._40_8_6...;
CV1239 mặc định 40/8/6, dấu điểm vào ô Điểm.
"""
import fitz, json, re, sys

PT2MM = 25.4 / 72.0
STAMP_BOX = [14, 6.5, 53, 19.5]      # hộp đỏ góc trên-trái, Owner duyệt 20/12
STAMP_DIEM_BOX = [18, 39, 53, 53]    # ô "Điểm" trống của CV1239


def cluster(vals, tol=6.0):
    groups = []
    for v in sorted(vals):
        if groups and abs(v - groups[-1][-1]) <= tol:
            groups[-1].append(v)
        else:
            groups.append([v])
    return [sum(g) / len(g) for g in groups]


def mm(p):
    return [round(p[0] * PT2MM, 2), round(p[1] * PT2MM, 2)]


def grid(pts, ncols, nrows):
    """pts: list (x,y) pt -> lưới [row][col] mm, sắp theo hàng rồi cột."""
    xs = cluster([p[0] for p in pts])
    ys = cluster([p[1] for p in pts])
    assert len(xs) == ncols and len(ys) == nrows, (len(xs), len(ys), ncols, nrows)
    out = [[None] * ncols for _ in range(nrows)]
    for x, y in pts:
        ci = min(range(ncols), key=lambda i: abs(xs[i] - x))
        ri = min(range(nrows), key=lambda i: abs(ys[i] - y))
        assert out[ri][ci] is None, "ô trùng trong lưới"
        out[ri][ci] = mm((x, y))
    assert all(c is not None for row in out for c in row), "lưới thiếu ô"
    return out


def _boxes(page):
    """Trả (circles, corners, boxes): ô tô, ô vuông góc, khung hộp in sẵn."""
    circles, corners, rects = [], [], []
    for d in page.get_drawings():
        r = d["rect"]
        w, h = r.width, r.height
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        black = d["fill"] in ((0, 0, 0), (0.0, 0.0, 0.0))
        if black and 4 < w < 25 and abs(w - h) < 1.5:
            corners.append((cx, cy, w))
        elif d["fill"] is None and 7.5 < w < 11.5 and abs(w - h) < 1.5:
            circles.append((cx, cy))
        if r.width > 30 and r.height > 30 and any(it[0] == "re" for it in d["items"]):
            rects.append(r)
    # khử trùng tâm ô (CV1239 vẽ trùng 1 ô SBD)
    uniq = []
    for c in circles:
        if not any(abs(c[0] - u[0]) <= 2 and abs(c[1] - u[1]) <= 2 for u in uniq):
            uniq.append(c)
    # chỉ giữ ô vuông góc cỡ lớn nhất (loại dấu mốc nhỏ giữa phiếu CV1239)
    if corners:
        wmax = max(w for _, _, w in corners)
        corners = [(x, y) for x, y, w in corners if w >= 0.8 * wmax]
    # gom ô vào khung nhỏ nhất chứa nó; ô ngoài mọi khung bị loại (vòng nhãn)
    boxes = {}
    for cx, cy in uniq:
        containing = [r for r in rects
                      if r.x0 - 2 <= cx <= r.x1 + 2 and r.y0 - 2 <= cy <= r.y1 + 2]
        if not containing:
            continue
        r = min(containing, key=lambda r: r.width * r.height)
        boxes.setdefault((r.x0, r.y0, r.x1, r.y1), []).append((cx, cy))
    ordered = sorted(boxes.items(),
                     key=lambda kv: (round(kv[0][1] / 30), kv[0][0]))
    return uniq, corners, ordered


def _classify(rect, pts):
    """Phân loại một khung: header / p1 / p2 / p3 theo cấu trúc lưới."""
    n = len(pts)
    cols = len(cluster([p[0] for p in pts]))
    rows = len(cluster([p[1] for p in pts]))
    if rect[1] < 200 and rows == 10 and n == cols * 10 and 3 <= cols <= 8:
        return "header"
    if n % 43 == 0:
        return "p3"
    if rows == 4 and n % 8 == 0 and cols == n // 4:
        return "p2"
    if cols == 4 and n % 4 == 0 and rows == n // 4 and rows >= 10:
        return "p1"
    raise ValueError("không phân loại được khung %s: %d ô, %d cột, %d hàng"
                     % (tuple(round(v) for v in rect), n, cols, rows))


def extract(pdf, n1, n2, n3, stamp_mm=None, stamp_style="box", name=None):
    doc = fitz.open(pdf)
    page = doc[0]
    _, corners, boxes = _boxes(page)
    header, p1, p2, p3 = [], [], [], []
    for rect, pts in boxes:
        kind = _classify(rect, pts)
        if kind == "header":
            header.append((rect, pts))
        elif kind == "p1":
            p1.extend(grid(pts, 4, len(pts) // 4))
        elif kind == "p2":
            g = grid(pts, len(pts) // 4, 4)          # [ý][cột Đúng/Sai từng câu]
            for q in range(len(pts) // 8):
                p2.append([[g[i][2 * q], g[i][2 * q + 1]] for i in range(4)])
        else:  # p3: mỗi câu 43 ô = dấu trừ + 2 phẩy + lưới số 4 cột x 10 hàng
            cols = cluster([p[0] for p in pts])
            assert len(cols) == 4 * (len(pts) // 43), "Phần III lệch số cột"
            for q in range(len(pts) // 43):
                sub = [p for p in pts
                       if cols[4 * q] - 6 <= p[0] <= cols[4 * q + 3] + 6]
                assert len(sub) == 43, "Phần III câu %d có %d ô" % (q + 1, len(sub))
                sub.sort(key=lambda p: p[1])
                dash, comma, digits = sub[0], sorted(sub[1:3]), sub[3:]
                p3.append({"dash": mm(dash),
                           "comma": [mm(c) for c in comma],
                           "digits": grid(digits, 4, 10)})
    assert len(header) == 2, "đầu phiếu có %d khung SBD/mã đề, kỳ vọng 2" % len(header)
    header.sort(key=lambda hp: hp[0][0])
    sbd = grid(header[0][1], len(header[0][1]) // 10, 10)
    ma_de = grid(header[1][1], len(header[1][1]) // 10, 10)
    got = (len(p1), len(p2), len(p3))
    assert got == (n1, n2, n3), \
        "sức chứa đếm được %s lệch kỳ vọng %s — dừng, không đoán" % (got, (n1, n2, n3))
    geo = {"page_mm": [round(page.rect.width * PT2MM, 2),
                       round(page.rect.height * PT2MM, 2)],
           "pages": len(doc),
           "capacity": [n1, n2, n3],
           "sbd_digits": len(sbd[0]), "ma_de_digits": len(ma_de[0]),
           "stamp_mm": stamp_mm or STAMP_BOX,
           "stamp_style": stamp_style,
           "corners_mm": [mm(c) for c in sorted(corners, key=lambda p: (p[1], p[0]))],
           "sbd": sbd, "ma_de": ma_de, "p1": p1, "p2": p2, "p3": p3}
    if name:
        geo = {"name": name, **geo}
    return geo


def capacity_from_name(path):
    m = re.search(r"_(\d+)_(\d+)_(\d+)(?:_|\.|$)", path)
    if m:
        return tuple(int(v) for v in m.groups())
    if "CV1239" in path:
        return (40, 8, 6)
    raise ValueError("không suy được sức chứa từ tên file %s" % path)


if __name__ == "__main__":
    pdf, out = sys.argv[1], sys.argv[2]
    n1, n2, n3 = (int(v) for v in sys.argv[3:6]) if len(sys.argv) >= 6 \
        else capacity_from_name(pdf)
    if "CV1239" in pdf:
        geo = extract(pdf, n1, n2, n3, STAMP_DIEM_BOX, "diem_box", "CV1239")
    else:
        geo = extract(pdf, n1, n2, n3)
    json.dump(geo, open(out, "w"), ensure_ascii=False)
    print(out, "trang", geo["pages"], "sức chứa", geo["capacity"],
          "SBD", geo["sbd_digits"], "số, mã đề", geo["ma_de_digits"], "số,",
          "ô vuông góc", len(geo["corners_mm"]),
          "dấu điểm", geo["stamp_style"], geo["stamp_mm"])
