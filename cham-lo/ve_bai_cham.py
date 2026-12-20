#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ve_bai_cham.py — Vẽ bài chấm trả học sinh lên ảnh phiếu (nguyên mẫu 20/12/2026).

Thiết kế Owner đề xuất: ô tô đúng khoanh xanh, ô tô sai khoanh đỏ, ô đáp án
đúng học sinh chưa tô tô vàng; ghi điểm từng phần + tổng điểm để trả bài
bằng ảnh chấm.

Hình học mẫu F lấy từ TCV Mark (SHEET_F, đơn vị mm, phiếu 208x297).
Căn ảnh bằng 4 ô vuông đen góc phiếu -> phép biến đổi phối cảnh mm -> pixel.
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
    corners = []
    for tx, ty in [(0, 0), (W, 0), (W, H), (0, H)]:
        corners.append(min(cands, key=lambda p: (p[0] - tx) ** 2 + (p[1] - ty) ** 2))
    return corners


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
    thước ảnh, hợp file PDF cả phòng); 'band' dải điểm trên đầu ảnh."""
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
        blk, row = divmod(q, 10)
        xs, y = geo["P1_X"][blk], geo["P1_Y"][row]
        marked = list(ans) if ans else []
        if marked == [k]:
            ring(xs["ABCD".index(k)], y, GREEN)
        else:
            for m in marked:
                ring(xs["ABCD".index(m)], y, RED)
            yellow(xs["ABCD".index(k)], y)

    # Phần II
    for q, (row_ans, krow) in enumerate(zip(sheet["p2"], key_code["p2"])):
        xs = geo["P2_X"][q]
        for i, (a, k) in enumerate(zip(row_ans, krow)):
            y = geo["P2_Y"][i]
            ki = 0 if k == "D" else 1
            if a == k:
                ring(xs[ki], y, GREEN)
            elif a in ("D", "S"):
                ring(xs[0 if a == "D" else 1], y, RED)
                yellow(xs[ki], y)
            elif a == "X":
                ring(xs[0], y, RED)
                ring(xs[1], y, RED)
                yellow(xs[ki], y)
            else:  # bỏ trống
                yellow(xs[ki], y)

    # Phần III: khung quanh khối câu + nhãn đáp án đúng khi sai
    from cham_lo import parse_num
    for q, (ans, k) in enumerate(zip(sheet["p3"], key_code["p3"])):
        xs = geo["P3_X"][q]
        x0, y0 = apply_h(H, xs[0] - 4.2, geo["P3_DASH"] - 5.5)
        x1, y1 = apply_h(H, xs[3] + 4.2, geo["P3_D"][-1] + 4.5)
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
        x0, y0 = apply_h(H, 13, 6.5)
        x1, y1 = apply_h(H, 52, 19.5)
        d2.rounded_rectangle([x0, y0, x1, y1], radius=int(2 * scale),
                             fill=(255, 255, 255, 70),
                             outline=RED + (255,), width=max(4, int(0.7 * scale)))
        cx = (x0 + x1) / 2
        f_big = font(int(6 * scale))
        t = "ĐIỂM: %s" % fmt(score["tong"])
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
    img = Image.open(img_path).convert("RGB")
    corners_px = detect_corners(img)
    H = homography(geo["CORNERS"], corners_px)
    scale = np.hypot(corners_px[1][0] - corners_px[0][0],
                     corners_px[1][1] - corners_px[0][1]) / (
        geo["CORNERS"][1][0] - geo["CORNERS"][0][0])
    d2 = ImageDraw.Draw(img, "RGBA")
    x0, y0 = apply_h(H, 13, 6.5)
    x1, y1 = apply_h(H, 52, 19.5)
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
