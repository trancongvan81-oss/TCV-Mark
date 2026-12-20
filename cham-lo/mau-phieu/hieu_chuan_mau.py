"""Hiệu chuẩn hình học mẫu phiếu từ PDF mẫu trắng (vector): trích tâm mọi ô
tô + ô vuông góc, xuất JSON mm để ve_bai_cham vẽ khoanh đúng vị trí."""
import fitz, json, sys

PT2MM = 25.4 / 72.0

def cluster(vals, tol=6.0):
    groups = []
    for v in sorted(vals):
        if groups and abs(v - groups[-1][-1]) <= tol:
            groups[-1].append(v)
        else:
            groups.append([v])
    return [sum(g)/len(g) for g in groups]

def grid(pts, ncols, nrows):
    """pts: list (x,y) pt -> lưới [row][col] mm, sắp theo hàng rồi cột."""
    xs = cluster([p[0] for p in pts]); ys = cluster([p[1] for p in pts])
    assert len(xs) == ncols and len(ys) == nrows, (len(xs), len(ys), ncols, nrows)
    out = [[None]*ncols for _ in range(nrows)]
    for x, y in pts:
        ci = min(range(ncols), key=lambda i: abs(xs[i]-x))
        ri = min(range(nrows), key=lambda i: abs(ys[i]-y))
        assert out[ri][ci] is None
        out[ri][ci] = [round(x*PT2MM, 2), round(y*PT2MM, 2)]
    return out

def extract(pdf):
    doc = fitz.open(pdf); page = doc[0]
    circles, corners = [], []
    for d in page.get_drawings():
        r = d["rect"]; w, h = r.width, r.height
        cx, cy = (r.x0+r.x1)/2, (r.y0+r.y1)/2
        if d["fill"] in ((0,0,0), (0.0,0.0,0.0)) and 5 < w < 25 and abs(w-h) < 1.5:
            corners.append((cx, cy))
        elif 6 < w < 16 and abs(w-h) < 1.5:
            circles.append((cx, cy, w))
    big = [(x,y) for x,y,w in circles if w > 9]          # SBD + mã đề
    small = [(x,y) for x,y,w in circles if w <= 9]
    # SBD 8 cột trái, mã đề 4 cột phải (tách theo khoảng trống x lớn nhất)
    xs = sorted(set(round(x) for x,y in big))
    gaps = [(xs[i+1]-xs[i], xs[i]) for i in range(len(xs)-1)]
    split = max(gaps)[1]
    sbd = grid([(x,y) for x,y in big if x <= split+3], 8, 10)
    made = grid([(x,y) for x,y in big if x > split+3], 4, 10)
    # Phần I: y 300-470, 4 khối x 10 hàng x 4 cột
    p1pts = [(x,y) for x,y in small if 300 < y < 470]
    blocks = []
    bxs = cluster([x for x,y in p1pts], tol=30)
    # gom theo 4 cụm x cách nhau lớn
    p1pts.sort(key=lambda p: p[0])
    groups, cur = [], [p1pts[0]]
    for p in p1pts[1:]:
        if p[0] - cur[-1][0] > 28:
            groups.append(cur); cur = [p]
        else:
            cur.append(p)
    groups.append(cur)
    assert [len(g) for g in groups] == [40,40,40,40], [len(g) for g in groups]
    p1 = []
    for g in groups:
        p1.extend(grid(g, 4, 10))   # 10 hàng, mỗi hàng 1 câu A-D
    # Phần II: y 500-575, 8 câu x 4 ý x 2 cột (Đúng/Sai)
    p2pts = sorted([(x,y) for x,y in small if 500 < y < 575], key=lambda p: p[0])
    groups, cur = [], [p2pts[0]]
    for p in p2pts[1:]:
        if p[0] - cur[-1][0] > 28:
            groups.append(cur); cur = [p]
        else:
            cur.append(p)
    groups.append(cur)
    assert [len(g) for g in groups] == [8]*8, [len(g) for g in groups]
    p2 = [grid(g, 2, 4) for g in groups]  # [câu][ý][Đúng,Sai]
    # Phần III: y > 600, 6 khối: dấu trừ, phẩy x2, lưới 4 cột x 10 hàng số
    p3pts = sorted([(x,y) for x,y in small if y > 600], key=lambda p: p[0])
    groups, cur = [], [p3pts[0]]
    for p in p3pts[1:]:
        if p[0] - cur[-1][0] > 28:
            groups.append(cur); cur = [p]
        else:
            cur.append(p)
    groups.append(cur)
    assert [len(g) for g in groups] == [43]*6, [len(g) for g in groups]
    p3 = []
    for g in groups:
        g.sort(key=lambda p: p[1])
        dash, comma, digits = g[0], sorted(g[1:3]), g[3:]
        p3.append({"dash": [round(dash[0]*PT2MM,2), round(dash[1]*PT2MM,2)],
                   "comma": [[round(x*PT2MM,2), round(y*PT2MM,2)] for x,y in comma],
                   "digits": grid(digits, 4, 10)})
    return {"page_mm": [round(page.rect.width*PT2MM,2), round(page.rect.height*PT2MM,2)],
            "corners_mm": [[round(x*PT2MM,2), round(y*PT2MM,2)]
                           for x,y in sorted(corners, key=lambda p:(p[1],p[0]))],
            "sbd": sbd, "ma_de": made, "p1": p1, "p2": p2, "p3": p3}

if __name__ == "__main__":
    geo = extract(sys.argv[1])
    json.dump(geo, open(sys.argv[2], "w"), ensure_ascii=False)
    print("corners", len(geo["corners_mm"]), "sbd", len(geo["sbd"]), "x", len(geo["sbd"][0]),
          "ma_de", len(geo["ma_de"]), "x", len(geo["ma_de"][0]),
          "p1", len(geo["p1"]), "p2", len(geo["p2"]), "p3", len(geo["p3"]))
