#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cham_lo.py — Công cụ hỗ trợ quy trình chấm lô scan + Drive (TCV Mark).

Thiết kế đã chốt với Owner 20/12/2026:
  scan phiếu phẳng -> up Drive -> hai lượt đọc độc lập -> đối chiếu 1-1 từng ô
  -> kiểm cấu trúc -> chấm điểm -> Excel kết quả + danh sách rà soát.

Script này KHÔNG đọc ảnh. Việc đọc phiếu do trợ lý (vision) làm hai lượt độc
lập, xuất ra pass1.json / pass2.json theo schema trong QUY_TRINH_CHAM_LO.md.
Script lo phần máy móc: nạp đáp án, đối chiếu, kiểm cấu trúc, chấm, xuất Excel.

Lệnh:
  key     <dap_an.xlsx> <key.json>
  qc      <thư mục ảnh | ảnh...>          QC ảnh đầu vào
  compare <pass1.json> <pass2.json> <key.json> <merged.json> [--roster roster.json]
  score   <merged.json> <key.json> <ket_qua.xlsx> [--config config.json] [--roster roster.json]

Sáu bước chặn lỗi bổ sung chốt 20/12/2026 (chi tiết QUY_TRINH_CHAM_LO.md):
lượt đọc hai trên ảnh cắt vùng + lượt ba phóng đại phân xử ô mơ hồ; kiểm
chứng đáp án với đề + rà bất thường thống kê; đối chiếu số lượng với danh
sách; đối chiếu chữ viết tay với ô tô; phiếu kiểm chứng biết trước điểm mỗi
đợt; QC ảnh đầu vào.
"""
import json
import re
import sys
from decimal import Decimal, InvalidOperation

# ---------------------------------------------------------------- đáp án

def _norm_tf(s):
    """'ĐSĐS' -> ['D','S','D','S']"""
    return [("D" if ch in "ĐD" else "S") for ch in str(s).strip()]

def _shape(v):
    """Phân loại một ô đáp án: 'mcq' | 'tf' | 'num' | 'tl' | None"""
    if v is None:
        return None
    s = str(v).strip()
    if s == "":
        return None
    if s.upper() == "TL":
        return "tl"
    if re.fullmatch(r"[A-Da-d]", s):
        return "mcq"
    if re.fullmatch(r"[ĐDS]{4}", s):
        return "tf"
    return "num"

def parse_key(xlsx_path):
    """Đọc file đáp án Excel (chuẩn TN Maker BTPRO hoặc chuẩn TCV) -> dict."""
    import openpyxl
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    ws = wb["BTPRO"] if "BTPRO" in wb.sheetnames else wb[wb.sheetnames[0]]

    header = [c.value for c in ws[1]]
    codes = []
    for v in header[1:]:
        if v is None or str(v).strip() == "":
            continue
        codes.append(str(v).strip().zfill(4))

    # Đọc toàn bộ cột đáp án theo từng mã, giữ thứ tự hàng.
    cols = {}
    for j, code in enumerate(codes, start=2):
        vals = []
        for r in range(2, ws.max_row + 1):
            vals.append(ws.cell(row=r, column=j).value)
        # Bỏ hàng trống ở cuối
        while vals and (vals[-1] is None or str(vals[-1]).strip() == ""):
            vals.pop()
        cols[code] = vals

    if not codes:
        raise SystemExit("Không thấy mã đề nào ở hàng 1 của file đáp án.")

    # Xác định cấu trúc n1/n2/n3 từ hình dạng giá trị của mã đầu tiên.
    first = cols[codes[0]]
    shapes = [_shape(v) for v in first]
    n1 = shapes.count("mcq")
    n2 = shapes.count("tf")
    n3 = shapes.count("num")
    n_tl = shapes.count("tl")
    if n1 + n2 + n3 + n_tl != len([s for s in shapes if s]):
        raise SystemExit("Cấu trúc đáp án không phân khối được: %r" % (shapes,))

    out = {"n1": n1, "n2": n2, "n3": n3, "n_tl": n_tl, "codes": {}}
    for code, vals in cols.items():
        p1, p2, p3 = [], [], []
        for v in vals:
            sh = _shape(v)
            if sh == "mcq":
                p1.append(str(v).strip().upper())
            elif sh == "tf":
                p2.append(_norm_tf(v))
            elif sh == "num":
                p3.append(str(v).strip())
            # 'tl' bỏ qua: tự luận không chấm bằng phiếu tô
        if (len(p1), len(p2), len(p3)) != (n1, n2, n3):
            raise SystemExit(
                "Mã %s lệch cấu trúc: %d/%d/%d, kỳ vọng %d/%d/%d"
                % (code, len(p1), len(p2), len(p3), n1, n2, n3))
        out["codes"][code] = {"p1": p1, "p2": p2, "p3": p3}
    return out

# ---------------------------------------------------------------- đối chiếu

def _cells(sheet):
    """Trả về dict vị trí -> giá trị đọc, để đối chiếu 1-1."""
    d = {"SBD": sheet.get("sbd"), "Mã đề": sheet.get("ma_de"),
         "SBD viết tay": sheet.get("sbd_tay"),
         "Mã đề viết tay": sheet.get("ma_de_tay"),
         "Họ tên viết tay": sheet.get("ho_ten_tay")}
    for i, v in enumerate(sheet.get("p1") or [], 1):
        d["Phần I Câu %d" % i] = v
    for i, row in enumerate(sheet.get("p2") or [], 1):
        for k, v in enumerate(row or [], 1):
            d["Phần II Câu %d ý %s" % (i, "abcd"[k - 1])] = v
    for i, v in enumerate(sheet.get("p3") or [], 1):
        d["Phần III Câu %d" % i] = v
    return d

def _notices(sheet):
    """Ghi chú không chặn chấm: tô hai ô, bỏ trống, ô không hợp lệ."""
    out = []
    for i, v in enumerate(sheet.get("p1") or [], 1):
        if v is None or v == "":
            out.append("Phần I Câu %d bỏ trống" % i)
        elif len(str(v)) > 1:
            out.append("Phần I Câu %d tô hai ô (%s)" % (i, v))
    for i, row in enumerate(sheet.get("p2") or [], 1):
        for k, v in enumerate(row or [], 1):
            if v in (None, "", "-"):
                out.append("Phần II Câu %d ý %s bỏ trống" % (i, "abcd"[k - 1]))
            elif v == "X":
                out.append("Phần II Câu %d ý %s tô cả Đúng/Sai" % (i, "abcd"[k - 1]))
    for i, v in enumerate(sheet.get("p3") or [], 1):
        if v is None or v == "":
            out.append("Phần III Câu %d bỏ trống" % i)
        elif parse_num(v) is None:
            out.append("Phần III Câu %d không đọc thành số (%r)" % (i, v))
    return out

def parse_num(s):
    """'2,80' -> Decimal('2.80'); không hợp lệ -> None."""
    if s is None:
        return None
    t = str(s).strip().replace(",", ".")
    if not re.fullmatch(r"-?\d+(\.\d+)?", t):
        return None
    try:
        return Decimal(t)
    except InvalidOperation:
        return None

def compare(pass1, pass2, key, roster=None):
    by2 = {s["file"]: s for s in pass2}
    merged = []
    for s1 in pass1:
        f = s1["file"]
        s2 = by2.get(f)
        flags = []          # chặn chấm -> REVIEW
        if s2 is None:
            flags.append("Thiếu lượt đọc 2")
            disagreements = []
        else:
            c1, c2 = _cells(s1), _cells(s2)
            disagreements = [
                {"vi_tri": pos, "luot1": c1.get(pos), "luot2": c2.get(pos)}
                for pos in sorted(set(c1) | set(c2))
                if c1.get(pos) != c2.get(pos)
            ]
            if disagreements:
                flags.append("Hai lượt đọc lệch %d ô" % len(disagreements))

        sbd = str(s1.get("sbd") or "")
        ma = str(s1.get("ma_de") or "")
        if not re.fullmatch(r"\d{8}", sbd):
            flags.append("SBD không đủ 8 số (%r)" % sbd)
        if not re.fullmatch(r"\d{4}", ma):
            flags.append("Mã đề không đủ 4 số (%r)" % ma)
        elif ma not in key["codes"]:
            flags.append("Mã đề %s không có trong đáp án (fail-closed)" % ma)
        if roster is not None and sbd not in roster:
            flags.append("SBD %s không có trong danh sách thí sinh" % sbd)
        # Chữ viết tay đối chiếu ô tô: lệch thì gắn cờ, Owner quyết, không tự sửa.
        if s1.get("sbd_tay") and str(s1["sbd_tay"]) != sbd:
            flags.append("SBD viết tay %s lệch ô tô %s" % (s1["sbd_tay"], sbd))
        if s1.get("ma_de_tay") and str(s1["ma_de_tay"]) != ma:
            flags.append("Mã đề viết tay %s lệch ô tô %s" % (s1["ma_de_tay"], ma))

        merged.append({
            "file": f,
            "sbd": sbd,
            "ma_de": ma,
            "sbd_tay": s1.get("sbd_tay"), "ma_de_tay": s1.get("ma_de_tay"),
            "ho_ten_tay": s1.get("ho_ten_tay"),
            "p1": s1.get("p1"), "p2": s1.get("p2"), "p3": s1.get("p3"),
            "status": "REVIEW" if flags else "OK",
            "flags": flags,
            "disagreements": disagreements if s2 is not None else [],
            "notices": _notices(s1),
        })

    # Phiếu quét hai lần (Owner chốt 20/12): trùng SBD mà đáp án giống hệt
    # từng ô thì chỉ chấm một bản, bản trùng bỏ qua ghi rõ; trùng SBD mà
    # đáp án khác nhau thì cả nhóm REVIEW để Owner quyết.
    groups = {}
    for s in merged:
        if re.fullmatch(r"\d{8}", s["sbd"]):
            groups.setdefault(s["sbd"], []).append(s)
    for sbd, group in groups.items():
        if len(group) < 2:
            continue
        sig = lambda s: json.dumps([s["ma_de"], s["p1"], s["p2"], s["p3"]],
                                   ensure_ascii=False, sort_keys=True)
        if len({sig(s) for s in group}) == 1:
            for dup in group[1:]:
                if dup["status"] == "OK":
                    dup["status"] = "TRUNG_QUET"
                dup["notices"].append(
                    "Quét trùng phiếu %s — chỉ chấm một bản" % group[0]["file"])
        else:
            for s in group:
                s["flags"].append(
                    "Trùng SBD %s nhưng đáp án khác nhau (%s) — Owner quyết"
                    % (sbd, ", ".join(g["file"] for g in group)))
                s["status"] = "REVIEW"

    # Đối chiếu số lượng với danh sách: thiếu phiếu / phiếu ngoài danh sách.
    recon = None
    if roster is not None:
        co_phieu = {s["sbd"] for s in merged}
        recon = {
            "thieu_phieu": sorted(set(roster) - co_phieu),
            "ngoai_danh_sach": sorted(co_phieu - set(roster)),
        }
    return merged, recon

# ---------------------------------------------------------------- chấm điểm

DEFAULT_CONFIG = {
    "p1_total": 3.0,                    # tổng điểm Phần I
    "p2_per_q": 1.0,                   # điểm mỗi câu Phần II
    "p3_total": 3.0,                    # tổng điểm Phần III
    "thang_p2": [0, 0.1, 0.25, 0.5, 1],  # thang Bộ theo số ý đúng 0..4
}

def score_sheet(sheet, key, cfg):
    k = key["codes"][sheet["ma_de"]]
    n1, n2, n3 = key["n1"], key["n2"], key["n3"]

    dung1 = sum(1 for a, b in zip(sheet["p1"] or [], k["p1"]) if a == b)
    diem1 = cfg["p1_total"] * dung1 / n1 if n1 else 0.0

    diem2 = 0.0
    chi_tiet2 = []
    for row, krow in zip(sheet["p2"] or [], k["p2"]):
        dung_y = sum(1 for a, b in zip(row or [], krow) if a == b)
        chi_tiet2.append(dung_y)
        diem2 += cfg["thang_p2"][dung_y] * cfg["p2_per_q"]

    dung3 = 0
    for a, b in zip(sheet["p3"] or [], k["p3"]):
        va, vb = parse_num(a), parse_num(b)
        if va is not None and vb is not None and va == vb:
            dung3 += 1
    diem3 = cfg["p3_total"] * dung3 / n3 if n3 else 0.0

    tong = diem1 + diem2 + diem3
    return {
        "dung1": dung1, "diem1": round(diem1, 2),
        "chi_tiet2": chi_tiet2, "diem2": round(diem2, 2),
        "dung3": dung3, "diem3": round(diem3, 2),
        "tong": round(tong + 1e-9, 2),
    }

def anomaly(merged, key):
    """Rà bất thường sau chấm: dấu hiệu đáp án/mã đề sai từ nguồn.

    Trả về (theo_ma, theo_cau, canh_bao). Ngưỡng chỉ kích hoạt khi đủ mẫu:
    mã đề trung bình thấp hơn trung bình chung >= 1,5 (mã có >= 10 bài);
    câu tỉ lệ đúng < 5% (lô >= 20 bài đã chấm).
    """
    ok = [s for s in merged if s["status"] == "OK" and "score" in s]
    theo_ma = {}
    for s in ok:
        theo_ma.setdefault(s["ma_de"], []).append(s["score"]["tong"])
    theo_ma = {m: (len(v), round(sum(v) / len(v), 2))
               for m, v in sorted(theo_ma.items())}

    theo_cau = []
    for phan, n in (("p1", key["n1"]), ("p3", key["n3"])):
        for i in range(n):
            dung = 0
            for s in ok:
                k = key["codes"][s["ma_de"]][phan][i]
                a = (s[phan] or [None] * n)[i]
                if phan == "p1":
                    dung += (a == k)
                else:
                    va, vb = parse_num(a), parse_num(k)
                    dung += (va is not None and vb is not None and va == vb)
            theo_cau.append(("%s Câu %d" % ("Phần I" if phan == "p1" else "Phần III", i + 1),
                             dung, len(ok)))
    for i in range(key["n2"]):
        dung_y = tong_y = 0
        for s in ok:
            krow = key["codes"][s["ma_de"]]["p2"][i]
            row = (s["p2"] or [[]] * key["n2"])[i] or []
            dung_y += sum(1 for a, b in zip(row, krow) if a == b)
            tong_y += 4
        theo_cau.append(("Phần II Câu %d (theo ý)" % (i + 1), dung_y, tong_y))

    canh_bao = []
    if ok:
        chung = sum(s["score"]["tong"] for s in ok) / len(ok)
        for ma, (n, tb) in theo_ma.items():
            if n >= 10 and chung - tb >= 1.5:
                canh_bao.append(
                    "Mã đề %s trung bình %.2f, thấp hơn trung bình chung %.2f "
                    "tới %.2f (%d bài) — kiểm tra đáp án/mã đề"
                    % (ma, tb, chung, chung - tb, n))
        if len(ok) >= 20:
            for ten, dung, tong in theo_cau:
                if tong and dung / tong < 0.05:
                    canh_bao.append(
                        "%s chỉ %d/%d đúng (%.1f%%) — kiểm tra đáp án câu này"
                        % (ten, dung, tong, 100.0 * dung / tong))
    return theo_ma, theo_cau, canh_bao

def write_excel(merged, key, cfg, roster, out_path):
    import openpyxl
    from openpyxl.chart import BarChart, Reference
    from openpyxl.styles import Font, PatternFill

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Kết quả"
    head = ["STT", "SBD", "Họ tên", "Lớp", "Phòng", "Mã đề",
            "Phần I", "Phần II", "Phần III", "Tổng điểm",
            "Trạng thái", "Ghi chú"]
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="D9E2F3")

    scores = []
    rows = []
    for s in merged:
        info = (roster or {}).get(s["sbd"], {})
        if s["status"] == "OK":
            sc = score_sheet(s, key, cfg)
            s["score"] = sc
            scores.append(sc["tong"])
            rows.append((s["sbd"], [s["sbd"], info.get("name", ""),
                   info.get("cls", ""), info.get("room", ""), s["ma_de"],
                   sc["diem1"], sc["diem2"], sc["diem3"], sc["tong"],
                   "OK", "; ".join(s["notices"])]))
        else:
            rows.append((s["sbd"], [s["sbd"], info.get("name", ""),
                   info.get("cls", ""), info.get("room", ""), s["ma_de"],
                   None, None, None, None,
                   s["status"], "; ".join(s["flags"] + s["notices"])]))
    # Học sinh vắng (Owner chốt 20/12/2026): có trong danh sách nhưng không
    # có phiếu nào -> điểm -1, trạng thái VẮNG, chèn bài trắng đóng -1 vào
    # PDF bài chấm đúng vị trí SBD. Không tính vào trung bình/phổ điểm.
    absent = []
    if roster:
        co_phieu = {s["sbd"] for s in merged}
        absent = sorted(set(roster) - co_phieu)
        for sbd in absent:
            info = roster.get(sbd, {})
            rows.append((sbd, [sbd, info.get("name", ""), info.get("cls", ""),
                   info.get("room", ""), None, None, None, None, -1,
                   "VẮNG", "Vắng — không có phiếu, chèn bài trắng đóng điểm -1"]))
    for i, (_, row) in enumerate(sorted(rows, key=lambda r: r[0]), 1):
        ws.append([i] + row)
    for col, w in zip("ABCDEFGHIJKL", [6, 12, 24, 10, 10, 9, 10, 10, 10, 11, 11, 50]):
        ws.column_dimensions[col].width = w
    for r in ws.iter_rows(min_row=2, max_col=12):
        for c in r:
            if c.column_letter in "GHIJ" and isinstance(c.value, (int, float)):
                c.number_format = "0.00"
            if c.column_letter == "B":
                c.number_format = "@"

    # --- Thống kê
    st = wb.create_sheet("Thống kê")
    n_ok = len(scores)
    st.append(["Chỉ số", "Giá trị"])
    st.append(["Số phiếu đã chấm", n_ok])
    st.append(["Số phiếu REVIEW (chưa chấm)",
               sum(1 for s in merged if s["status"] == "REVIEW")])
    st.append(["Số phiếu quét trùng đã bỏ",
               sum(1 for s in merged if s["status"] == "TRUNG_QUET")])
    st.append(["Số học sinh vắng (điểm -1, không tính trung bình)",
               len(absent)])
    if scores:
        st.append(["Điểm trung bình", round(sum(scores) / n_ok, 2)])
        st.append(["Điểm cao nhất", max(scores)])
        st.append(["Điểm thấp nhất", min(scores)])
    st.append([])
    st.append(["Khoảng điểm", "Số bài"])
    bins = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5),
            (5, 6), (6, 7), (7, 8), (8, 9), (9, 10.01)]
    start = st.max_row + 1
    for lo, hi in bins:
        label = "%g–<%g" % (lo, min(hi, 10)) if hi <= 10 else "9–10"
        st.append([label, sum(1 for x in scores if lo <= x < hi)])
    st.append([])
    st.append(["Xếp loại", "Số bài"])
    for label, lo, hi in [("Yếu (<5)", 0, 5), ("Đạt (5–<6,5)", 5, 6.5),
                          ("Khá (6,5–<8)", 6.5, 8), ("Tốt (≥8)", 8, 10.01)]:
        st.append([label, sum(1 for x in scores if lo <= x < hi)])
    st.column_dimensions["A"].width = 28
    st.column_dimensions["B"].width = 14
    chart = BarChart()
    chart.title = "Phổ điểm"
    chart.y_axis.title = "Số bài"
    chart.x_axis.title = "Khoảng điểm"
    chart.add_data(Reference(st, min_col=2, min_row=start - 1,
                             max_row=start + len(bins) - 1), titles_from_data=True)
    chart.set_categories(Reference(st, min_col=1, min_row=start,
                                   max_row=start + len(bins) - 1))
    chart.legend = None
    st.add_chart(chart, "D2")

    # --- Rà soát
    rv = wb.create_sheet("Rà soát")
    rv.append(["Phiếu", "SBD", "Mã đề", "Vị trí lệch / lí do",
               "Lượt đọc 1", "Lượt đọc 2"])
    for c in rv[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="FCE4E4")
    for s in merged:
        for d in s["disagreements"]:
            rv.append([s["file"], s["sbd"], s["ma_de"], d["vi_tri"],
                       str(d["luot1"]), str(d["luot2"])])
        for fl in s["flags"]:
            if "lệch" not in fl:
                rv.append([s["file"], s["sbd"], s["ma_de"], fl, "", ""])
        if s["status"] == "TRUNG_QUET":
            rv.append([s["file"], s["sbd"], s["ma_de"],
                       "; ".join(s["notices"]), "", ""])
    for col, w in zip("ABCDEF", [34, 12, 9, 44, 14, 14]):
        rv.column_dimensions[col].width = w

    # --- Bất thường + phiếu kiểm chứng
    bt = wb.create_sheet("Bất thường")
    theo_ma, theo_cau, canh_bao = anomaly(merged, key)
    bt.append(["Phiếu kiểm chứng (biết trước điểm)"])
    bt["A1"].font = Font(bold=True)
    control = cfg.get("control") or {}
    control_fail = []
    if control:
        bt.append(["SBD", "Điểm kì vọng", "Điểm chấm ra", "Kết quả"])
        by_sbd = {s["sbd"]: s for s in merged}
        for sbd, expect in sorted(control.items()):
            s = by_sbd.get(str(sbd))
            got = s["score"]["tong"] if s and s["status"] == "OK" and "score" in s else None
            ok = got is not None and abs(got - float(expect)) < 0.005
            if not ok:
                control_fail.append(str(sbd))
            bt.append([str(sbd), float(expect), got, "ĐÚNG" if ok else "LỆCH — DỪNG ĐỢT"])
    else:
        bt.append(["(đợt này chưa khai phiếu kiểm chứng)"])
    bt.append([])
    bt.append(["Điểm trung bình theo mã đề"])
    bt.cell(row=bt.max_row, column=1).font = Font(bold=True)
    bt.append(["Mã đề", "Số bài", "Trung bình"])
    for ma, (n, tb) in theo_ma.items():
        bt.append([ma, n, tb])
    bt.append([])
    bt.append(["Tỉ lệ đúng theo câu"])
    bt.cell(row=bt.max_row, column=1).font = Font(bold=True)
    bt.append(["Câu", "Số đúng", "Tổng", "Tỉ lệ"])
    for ten, dung, tong in theo_cau:
        bt.append([ten, dung, tong, round(dung / tong, 3) if tong else None])
    bt.append([])
    bt.append(["Cảnh báo bất thường"])
    bt.cell(row=bt.max_row, column=1).font = Font(bold=True)
    if canh_bao:
        for cb in canh_bao:
            bt.append([cb])
    else:
        bt.append(["Không có cảnh báo theo ngưỡng đã chốt."])
    for col, w in zip("ABCD", [34, 14, 14, 22]):
        bt.column_dimensions[col].width = w

    wb.save(out_path)
    return scores, canh_bao, control_fail

def libreoffice_rewrite(path):
    """Ghi lại bằng LibreOffice để Excel thật mở không báo recover (cách v3)."""
    import os
    import shutil
    import subprocess
    import tempfile
    if not shutil.which("soffice"):
        return False
    with tempfile.TemporaryDirectory() as td:
        r = subprocess.run(
            ["soffice", "--headless", "--convert-to", "xlsx",
             "--outdir", td, os.path.abspath(path)],
            capture_output=True, text=True, timeout=180)
        out = os.path.join(td, os.path.basename(path))
        if r.returncode == 0 and os.path.exists(out):
            shutil.copyfile(out, path)
            return True
    return False

# ---------------------------------------------------------------- CLI

def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def _opt(args, name):
    if name in args:
        return args[args.index(name) + 1]
    return None

def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, args = argv[1], argv[2:]

    if cmd == "key":
        key = parse_key(args[0])
        with open(args[1], "w", encoding="utf-8") as f:
            json.dump(key, f, ensure_ascii=False, indent=1)
        print("Đáp án: %d mã đề, cấu trúc %d/%d/%d (tự luận %d)"
              % (len(key["codes"]), key["n1"], key["n2"], key["n3"], key["n_tl"]))
        return 0

    if cmd == "compare":
        pass1, pass2, key = _load(args[0]), _load(args[1]), _load(args[2])
        roster = _load(_opt(args, "--roster")) if _opt(args, "--roster") else None
        merged, recon = compare(pass1, pass2, key, roster)
        with open(args[3], "w", encoding="utf-8") as f:
            json.dump({"sheets": merged, "recon": recon}, f,
                      ensure_ascii=False, indent=1)
        ok = sum(1 for s in merged if s["status"] == "OK")
        rv = sum(1 for s in merged if s["status"] == "REVIEW")
        tq = sum(1 for s in merged if s["status"] == "TRUNG_QUET")
        print("Đối chiếu %d phiếu: %d OK, %d REVIEW, %d quét trùng đã bỏ"
              % (len(merged), ok, rv, tq))
        for s in merged:
            if s["status"] == "REVIEW":
                print("  REVIEW %s (SBD %s, mã %s): %s"
                      % (s["file"], s["sbd"], s["ma_de"], "; ".join(s["flags"])))
            elif s["status"] == "TRUNG_QUET":
                print("  TRÙNG QUÉT %s (SBD %s): %s"
                      % (s["file"], s["sbd"], "; ".join(s["notices"])))
        if recon is not None:
            print("Đối chiếu danh sách: thiếu phiếu %d SBD %s; "
                  "phiếu ngoài danh sách %d SBD %s"
                  % (len(recon["thieu_phieu"]), recon["thieu_phieu"],
                     len(recon["ngoai_danh_sach"]), recon["ngoai_danh_sach"]))
        return 0

    if cmd == "score":
        data, key = _load(args[0]), _load(args[1])
        merged = data["sheets"] if isinstance(data, dict) else data
        cfg = dict(DEFAULT_CONFIG)
        if _opt(args, "--config"):
            cfg.update(_load(_opt(args, "--config")))
        roster = _load(_opt(args, "--roster")) if _opt(args, "--roster") else None
        scores, canh_bao, control_fail = write_excel(merged, key, cfg, roster, args[2])
        rewritten = libreoffice_rewrite(args[2])
        print("Đã chấm %d phiếu, REVIEW %d, quét trùng đã bỏ %d. Excel: %s "
              "(LibreOffice ghi lại: %s)"
              % (len(scores),
                 sum(1 for s in merged if s["status"] == "REVIEW"),
                 sum(1 for s in merged if s["status"] == "TRUNG_QUET"),
                 args[2], "có" if rewritten else "không"))
        for s in merged:
            if s["status"] == "OK":
                sc = s["score"]
                print("  SBD %s mã %s: %.2f (%.2f · %.2f · %.2f)"
                      % (s["sbd"], s["ma_de"], sc["tong"],
                         sc["diem1"], sc["diem2"], sc["diem3"]))
        for cb in canh_bao:
            print("  CẢNH BÁO BẤT THƯỜNG: %s" % cb)
        if control_fail:
            print("  PHIẾU KIỂM CHỨNG LỆCH ĐIỂM: %s — DỪNG ĐỢT, tìm nguyên nhân"
                  % ", ".join(control_fail))
            return 1
        if cfg.get("control"):
            print("  Phiếu kiểm chứng: đúng toàn bộ %d phiếu." % len(cfg["control"]))
        return 0

    if cmd == "qc":
        # QC ảnh đầu vào: cờ ảnh quá nhỏ/nhẹ để trợ lý xem lại, yêu cầu scan lại.
        import os
        from PIL import Image
        paths = []
        for a in args:
            if os.path.isdir(a):
                paths += [os.path.join(a, f) for f in sorted(os.listdir(a))]
            else:
                paths.append(a)
        bad = 0
        for p in paths:
            if not p.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            try:
                with Image.open(p) as im:
                    w, h = im.size
            except Exception as e:
                print("  KHÔNG MỞ ĐƯỢC %s: %s" % (p, e))
                bad += 1
                continue
            size_kb = os.path.getsize(p) // 1024
            if min(w, h) < 1200 or size_kb < 100:
                print("  KIỂM TRA LẠI %s: %dx%d, %d KB — có thể mờ, cân nhắc scan lại"
                      % (p, w, h, size_kb))
                bad += 1
        print("QC %d ảnh: %d ảnh cần kiểm tra lại." % (len(paths), bad))
        return 0

    print("Lệnh không rõ: %s" % cmd)
    print(__doc__)
    return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv))
