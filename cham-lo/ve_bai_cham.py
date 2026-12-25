#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ve_bai_cham.py — Vẽ bài chấm trả học sinh lên ảnh phiếu (nguyên mẫu 20/12/2026).

Thiết kế Owner đề xuất: ô tô đúng khoanh xanh, ô tô sai khoanh đỏ, ô đáp án
đúng học sinh chưa tô tô vàng; ghi điểm từng phần + tổng điểm để trả bài
bằng ảnh chấm.

Hình học mẫu F lấy từ TCV Mark (SHEET_F, đơn vị mm, phiếu 208x297); mẫu
khác nạp từ JSON hiệu chuẩn trong mau-phieu/ (load_geo), ví dụ mẫu
M.2025.40.8.6 đã chấm 529 bài. Căn ảnh bằng 4 ô vuông đen góc phiếu ->
phép biến đổi phối cảnh mm -> pixel.
"""
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

GEO_F = {
    "PW": 208, "PH": 297, "RB": 1.45,
    "CORNERS": [[6.69, 5.46], [202.41, 5.38], [202.46, 288.04], [6.65, 288.04]],
    "P1_X": [[22.54, 30.86, 39.18, 47.46], [69.52, 77.89, 86.23, 94.48],
             [116.52, 124.86, 133.21, 141.44], [163.53, 171.88, 180.17, 188.47]],
    "P1_Y": [108.98, 114.0, 118.99, 123.98, 128.97, 133.99, 138.99, 143.96, 148.98, 153.99],
    "P2_X": [[22.62, 30.81], [39.22, 47.53], [69.38, 77.86], [86.12, 94.48],
             [116.47, 124.78], [133.21, 141.44], [163.28, 171.7], [180.02, 188.47]],
    "P2_Y": [179.33, 184.34, 189.33, 194.3],
    "P3_X": [[21.46, 26.46, 31.45, 36.44], [51.4, 56.45, 61.44, 66.42],
             [81.44, 86.44, 91.43, 96.44], [111.43, 116.45, 121.45, 126.43],
             [141.39, 146.41, 151.44, 156.41], [171.42, 176.43, 181.42, 186.41]],
    "P3_DASH": 217.09, "P3_COMMA": 222.7,
    "P3_D": [228.28, 233.77, 239.37, 244.96, 250.52, 256.1, 261.68, 267.25, 272.79, 278.39],
}

def _normalize_geo(geo):
    """Chuẩn hoá hình học về một dạng duy nhất để vẽ:
    CORNERS 4 ô vuông góc [trái-trên, phải-trên, phải-dưới, trái-dưới] (mm),
    P1[câu] = 4 tâm ô A-D, P2[câu][ý] = 2 tâm ô Đúng/Sai,
    P3[câu] = khung [x0, y0, x1, y1] quanh khối câu, STAMP = khung dấu điểm.
    Nhận cả GEO_F (trích từ TCV Mark) lẫn JSON hiệu chuẩn mẫu mới
    (mau-phieu/hieu_chuan_mau.py xuất, ví dụ hinh_hoc_M2025_40_8_6.json)."""
    if isinstance(geo, str):
        with open(geo, encoding="utf-8") as f:
            geo = json.load(f)
    if "P1" in geo:
        geo.setdefault("STAMP", [14, 6.5, 53, 19.5])
        geo.setdefault("STAMP_STYLE", "box")
        return geo
    # hộp đỏ góc trên-trái cạnh tiêu đề, Owner duyệt vị trí 20/12/2026;
    # JSON hiệu chuẩn có stamp_mm/stamp_style riêng thì dùng của mẫu đó
    # (ví dụ CV1239 ghi vào ô "Điểm" có sẵn, stamp_style="diem_box").
    stamp = geo.get("stamp_mm", [14, 6.5, 53, 19.5])
    stamp_style = geo.get("stamp_style", "box")
    if "p1" in geo:  # JSON hiệu chuẩn từ PDF mẫu trắng
        cs = geo["corners_mm"]
        corners = [min(cs, key=lambda p: p[0] + p[1]),
                   max(cs, key=lambda p: p[0] - p[1]),
                   max(cs, key=lambda p: p[0] + p[1]),
                   min(cs, key=lambda p: p[0] - p[1])]
        p3 = []
        for blk in geo["p3"]:
            xs = [c[0] for row in blk["digits"] for c in row] + [blk["dash"][0]]
            p3.append([min(xs) - 4.2, blk["dash"][1] - 5.5,
                       max(xs) + 4.2, blk["digits"][-1][0][1] + 4.5])
        return {"CORNERS": corners, "RB": 1.45, "STAMP": stamp,
                "STAMP_STYLE": stamp_style,
                "P1": geo["p1"], "P2": geo["p2"], "P3": p3}
    # GEO_F: P1 4 khối x 10 hàng, P2 từng cặp cột Đúng/Sai, P3 lưới chữ số
    p1 = [[[x, geo["P1_Y"][row]] for x in blk]
          for blk in geo["P1_X"] for row in range(len(geo["P1_Y"]))]
    p2 = [[[[pair[0], y], [pair[1], y]] for y in geo["P2_Y"]]
          for pair in geo["P2_X"]]
    p3 = [[xs[0] - 4.2, geo["P3_DASH"] - 5.5, xs[3] + 4.2,
           geo["P3_D"][-1] + 4.5] for xs in geo["P3_X"]]
    return {"CORNERS": geo["CORNERS"], "RB": geo["RB"], "STAMP": stamp,
            "STAMP_STYLE": stamp_style,
            "P1": p1, "P2": p2, "P3": p3}


def load_geo(path):
    """Nạp hình học mẫu phiếu từ file JSON hiệu chuẩn (mau-phieu/*.json)."""
    return _normalize_geo(path)


GREEN = (22, 163, 74)
RED = (220, 38, 38)
YELLOW_FILL = (250, 204, 21, 170)
YELLOW_RING = (202, 138, 4)


def detect_corners(img):
    """Tìm tâm 4 ô vuông đen góc phiếu (trái-trên, phải-trên, phải-dưới, trái-dưới)."""
    a = np.asarray(img.convert("L"))
    dark = a < 80
    lab, n = ndimage.label(dark)
    objs = ndimage.find_objects(lab)
    H, W = a.shape
    cands = []
    for i, sl in enumerate(objs, 1):
        h = sl[0].stop - sl[0].start
        w = sl[1].stop - sl[1].start
        area = int((lab[sl] == i).sum())
        if 0.008 * W < w < 0.04 * W and 0.6 < w / max(h, 1) < 1.7 and area > 0.55 * w * h:
            cy = (sl[0].start + sl[0].stop) / 2
            cx = (sl[1].start + sl[1].stop) / 2
            cands.append((cx, cy))
    # Ô vuông góc phiếu nằm thành hai cột dọc hai mép phiếu; logo app quét
    # (CamScanner...) ở góc ảnh cũng đen vuông nhưng lệch khỏi hai cột đó,
    # chọn theo góc ảnh sẽ bắt nhầm logo -> lệch toàn bộ vòng khoanh.
    # Chỉ lấy ứng viên sát mép trái/phải nhất rồi chọn y cực trị mỗi bên.
    if not cands:
        raise ValueError("Không tìm thấy ô vuông góc phiếu")
    x_min = min(p[0] for p in cands)
    x_max = max(p[0] for p in cands)
    left = [p for p in cands if p[0] < x_min + 0.03 * W]
    right = [p for p in cands if p[0] > x_max - 0.03 * W]
    return [min(left, key=lambda p: p[1]), min(right, key=lambda p: p[1]),
            max(right, key=lambda p: p[1]), max(left, key=lambda p: p[1])]


def homography(src, dst):
    """Phép biến đổi phối cảnh src -> dst từ 4 cặp điểm."""
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A.append([-x, -y, -1, 0, 0, 0, u * x, u * y, u])
        A.append([0, 0, 0, -x, -y, -1, v * x, v * y, v])
    _, _, vt = np.linalg.svd(np.array(A, dtype=float))
    return vt[-1].reshape(3, 3)


def apply_h(H, x, y):
    p = H @ np.array([x, y, 1.0])
    return p[0] / p[2], p[1] / p[2]


def font(size, bold=True):
    names = ["/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    if not bold:
        names = [n.replace("-Bold", "-Regular") for n in names]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_graded(img_path, sheet, key_code, score, out_path, geo=GEO_F,
                score_mode="stamp"):
    """score_mode: 'stamp' ghi điểm mực đỏ ngay trên phiếu (giữ nguyên kích
    thước ảnh, hợp file PDF cả phòng); 'band' dải điểm trên đầu ảnh.
    geo: GEO_F, dict JSON hiệu chuẩn, hoặc đường dẫn file JSON hình học
    (ví dụ mau-phieu/hinh_hoc_M2025_40_8_6.json)."""
    geo = _normalize_geo(geo)
    for phan, khoa, n in (("Phần I", "P1", len(sheet["p1"])),
                          ("Phần II", "P2", len(sheet["p2"])),
                          ("Phần III", "P3", len(sheet["p3"]))):
        cap = len(geo[khoa])
        if n > cap:
            raise ValueError("%s có %d câu, vượt sức chứa %d câu của mẫu phiếu"
                             % (phan, n, cap))
    img = Image.open(img_path).convert("RGB")
    corners_px = detect_corners(img)
    H = homography(geo["CORNERS"], corners_px)
    # tỉ lệ px/mm trung bình từ cạnh trên
    scale = np.hypot(corners_px[1][0] - corners_px[0][0],
                     corners_px[1][1] - corners_px[0][1]) / (
        geo["CORNERS"][1][0] - geo["CORNERS"][0][0])
    r = geo["RB"] * scale * 1.55          # vòng khoanh rộng hơn ô tô
    lw = max(4, int(0.55 * scale))        # bề dày nét khoanh

    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    def ring(x_mm, y_mm, color):
        x, y = apply_h(H, x_mm, y_mm)
        d.ellipse([x - r, y - r, x + r, y + r], outline=color + (255,), width=lw)

    def yellow(x_mm, y_mm):
        x, y = apply_h(H, x_mm, y_mm)
        d.ellipse([x - r, y - r, x + r, y + r], fill=YELLOW_FILL,
                  outline=YELLOW_RING + (255,), width=lw)

    # Phần I
    for q, (ans, k) in enumerate(zip(sheet["p1"], key_code["p1"])):
        cells = geo["P1"][q]
        marked = list(ans) if ans else []
        if marked == [k]:
            ring(*cells["ABCD".index(k)], GREEN)
        else:
            for m in marked:
                ring(*cells["ABCD".index(m)], RED)
            yellow(*cells["ABCD".index(k)])

    # Phần II
    for q, (row_ans, krow) in enumerate(zip(sheet["p2"], key_code["p2"])):
        for i, (a, k) in enumerate(zip(row_ans, krow)):
            cells = geo["P2"][q][i]
            ki = 0 if k == "D" else 1
            if a == k:
                ring(*cells[ki], GREEN)
            elif a in ("D", "S"):
                ring(*cells[0 if a == "D" else 1], RED)
                yellow(*cells[ki])
            elif a == "X":
                ring(*cells[0], RED)
                ring(*cells[1], RED)
                yellow(*cells[ki])
            else:  # bỏ trống
                yellow(*cells[ki])

    # Phần III: khung quanh khối câu + nhãn đáp án đúng khi sai
    from cham_lo import parse_num
    for q, (ans, k) in enumerate(zip(sheet["p3"], key_code["p3"])):
        bx0, by0, bx1, by1 = geo["P3"][q]
        x0, y0 = apply_h(H, bx0, by0)
        x1, y1 = apply_h(H, bx1, by1)
        va, vb = parse_num(ans), parse_num(k)
        ok = va is not None and vb is not None and va == vb
        d.rounded_rectangle([x0, y0, x1, y1], radius=int(1.2 * scale),
                            outline=(GREEN if ok else RED) + (255,), width=lw)
        if not ok:
            label = "Đáp án: %s" % k
            f = font(int(3.4 * scale))
            tw = d.textlength(label, font=f)
            lx, ly = (x0 + x1 - tw) / 2, y0 - int(4.6 * scale)
            d.rounded_rectangle([lx - 8, ly - 4, lx + tw + 8, ly + int(4.2 * scale)],
                                radius=8, fill=YELLOW_FILL,
                                outline=YELLOW_RING + (255,), width=max(3, lw // 2))
            d.text((lx, ly), label, font=f, fill=(0, 0, 0, 255))

    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    def fmt(v):
        return ("%.2f" % v).replace(".", ",")

    if score_mode == "stamp":
        # Dấu điểm mực đỏ ở khoảng trống góc trên-trái, cạnh tiêu đề phiếu
        # (Owner chốt vị trí 20/12): đủ rộng, không đè nội dung nào, giữ
        # nguyên kích thước ảnh để PDF bài chấm khớp PDF scan.
        stamp = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d2 = ImageDraw.Draw(stamp)
        x0, y0 = apply_h(H, geo["STAMP"][0], geo["STAMP"][1])
        x1, y1 = apply_h(H, geo["STAMP"][2], geo["STAMP"][3])
        diem_box = geo.get("STAMP_STYLE") == "diem_box"
        if not diem_box:
            d2.rounded_rectangle([x0, y0, x1, y1], radius=int(2 * scale),
                                 fill=(255, 255, 255, 70),
                                 outline=RED + (255,), width=max(4, int(0.7 * scale)))
        cx = (x0 + x1) / 2
        f_big = font(int(6 * scale))
        # ô "Điểm" có sẵn nhãn in trên phiếu nên chỉ ghi số, không lặp "ĐIỂM:"
        t = fmt(score["tong"]) if diem_box else "ĐIỂM: %s" % fmt(score["tong"])
        d2.text((cx - d2.textlength(t, font=f_big) / 2, y0 + int(0.8 * scale)),
                t, font=f_big, fill=RED + (255,))
        f_sm = font(int(3.15 * scale))
        line = "I: %s · II: %s · III: %s" % (
            fmt(score["diem1"]), fmt(score["diem2"]), fmt(score["diem3"]))
        d2.text((cx - d2.textlength(line, font=f_sm) / 2,
                 y0 + int(8.2 * scale)),
                line, font=f_sm, fill=(28, 63, 148, 255))
        img = Image.alpha_composite(img.convert("RGBA"), stamp).convert("RGB")
        img.save(out_path, quality=90)
        return out_path

    # Dải điểm trên đầu ảnh (không che nội dung phiếu)
    band_h = int(11 * scale)
    band = Image.new("RGB", (img.width, band_h), (28, 63, 148))
    bd = ImageDraw.Draw(band)
    txt = ("SBD %s   ·   Mã đề %s   ·   Phần I: %s   ·   Phần II: %s   ·   "
           "Phần III: %s   ·   TỔNG: %s" % (
               sheet["sbd"], sheet["ma_de"],
               ("%.2f" % score["diem1"]).replace(".", ","),
               ("%.2f" % score["diem2"]).replace(".", ","),
               ("%.2f" % score["diem3"]).replace(".", ","),
               ("%.2f" % score["tong"]).replace(".", ",")))
    f = font(int(4.6 * scale))
    tw = bd.textlength(txt, font=f)
    bd.text(((img.width - tw) / 2, (band_h - int(4.6 * scale)) / 2 - 4),
            txt, font=f, fill=(255, 255, 255))
    out = Image.new("RGB", (img.width, img.height + band_h), (255, 255, 255))
    out.paste(band, (0, 0))
    out.paste(img, (0, band_h))
    out.save(out_path, quality=90)
    return out_path


def stamp_status(img_path, title, lines, out_path, geo=GEO_F, color=RED):
    """Đóng dấu trạng thái (CHỜ DUYỆT / TRÙNG QUÉT) lên trang chưa chấm."""
    geo = _normalize_geo(geo)
    img = Image.open(img_path).convert("RGB")
    corners_px = detect_corners(img)
    H = homography(geo["CORNERS"], corners_px)
    scale = np.hypot(corners_px[1][0] - corners_px[0][0],
                     corners_px[1][1] - corners_px[0][1]) / (
        geo["CORNERS"][1][0] - geo["CORNERS"][0][0])
    d2 = ImageDraw.Draw(img, "RGBA")
    x0, y0 = apply_h(H, geo["STAMP"][0], geo["STAMP"][1])
    x1, y1 = apply_h(H, geo["STAMP"][2], geo["STAMP"][3])
    if geo.get("STAMP_STYLE") != "diem_box":
        d2.rounded_rectangle([x0, y0, x1, y1], radius=int(2 * scale),
                             fill=(255, 255, 255, 70),
                             outline=color + (255,), width=max(4, int(0.7 * scale)))
    cx = (x0 + x1) / 2
    f_big = font(int(5.4 * scale))
    d2.text((cx - d2.textlength(title, font=f_big) / 2, y0 + int(0.8 * scale)),
            title, font=f_big, fill=color + (255,))
    f_sm = font(int(3.15 * scale))
    for i, line in enumerate(lines[:1]):
        d2.text((cx - d2.textlength(line, font=f_sm) / 2,
                 y0 + int(8.2 * scale)),
                line, font=f_sm, fill=(28, 63, 148, 255))
    img.save(out_path, quality=90)
    return out_path


def make_absent_page(blank_img_path, sbd, out_path, geo=GEO_F):
    """Bài trắng cho học sinh vắng (Owner chốt 20/12/2026): chèn trang phiếu
    trắng đóng điểm -1 vào đúng vị trí SBD trong PDF bài chấm, để PDF đủ
    một trang cho mỗi học sinh trong danh sách."""
    geo_n = _normalize_geo(geo)
    title = "-1" if geo_n.get("STAMP_STYLE") == "diem_box" else "ĐIỂM: -1"
    return stamp_status(blank_img_path, title,
                        ["SBD %s · Vắng" % sbd], out_path, geo=geo)


if __name__ == "__main__":
    import sys
    base = "thu-nghiem-20261220"
    key = json.load(open("%s/key.json" % base))
    merged = json.load(open("%s/merged.json" % base))["sheets"]
    sys.path.insert(0, ".")
    from cham_lo import score_sheet, DEFAULT_CONFIG
    for s in merged:
        if s["status"] != "OK":
            continue
        sc = score_sheet(s, key, DEFAULT_CONFIG)
        out = "%s/bai-cham-%s.jpg" % (base, s["sbd"])
        draw_graded("%s/anh/%s" % (base, s["file"]), s,
                    key["codes"][s["ma_de"]], sc, out)
        print("Đã vẽ", out, "tổng %.2f" % sc["tong"])

    # Demo PDF cả phòng: trang sắp xếp theo SBD tăng dần (Owner chốt 20/12:
    # scan không đúng thứ tự vẫn trả bài chấm đúng thứ tự SBD), trang
    # REVIEW đóng dấu CHỜ DUYỆT và xếp cuối, không mất trang nào.
    pages = []
    for s in sorted(merged, key=lambda s: (s["status"] != "OK", s["sbd"])):
        if s["status"] == "OK":
            pages.append(Image.open("%s/bai-cham-%s.jpg" % (base, s["sbd"])))
        else:
            out = "%s/bai-cham-%s.jpg" % (base, s["sbd"])
            stamp_status("%s/anh/%s" % (base, s["file"]), "CHỜ DUYỆT",
                         ["SBD %s · Mã đề %s" % (s["sbd"], s["ma_de"])], out)
            pages.append(Image.open(out))
    pdf = "%s/bai-cham-ca-phong-mau.pdf" % base
    pages[0].save(pdf, save_all=True, append_images=pages[1:])
    print("Đã gộp PDF cả phòng mẫu:", pdf, len(pages), "trang")
