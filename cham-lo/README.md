# Chấm lô scan + Drive — TCV Mark

Quy trình chấm trắc nghiệm theo lô: scan toàn bộ phiếu (điện thoại scan cả
phòng thành một file PDF, hoặc máy scan từng phiếu) → up Google Drive → trợ
lý chấm với rà soát đối chiếu 1-1 từng ô tô → trả Excel kết quả + PDF/ảnh
bài chấm (khoanh xanh ô đúng, đỏ ô sai, vàng ô đáp án đúng chưa tô, dấu điểm
mực đỏ ở góc trên-trái phiếu, hoặc ghi vào ô "Điểm" có sẵn nếu mẫu có).

- `QUY_TRINH_CHAM_LO.md` — văn bản quy trình đã chốt (đọc file này trước).
- `cham_lo.py` — công cụ máy móc: nạp đáp án (`key`), kiểm ảnh (`qc`), đối
  chiếu hai lượt đọc 1-1 (`compare`), chấm + xuất Excel thống kê/biểu đồ/rà
  soát/bất thường (`score`).
- `ve_bai_cham.py` — vẽ ảnh bài chấm + dấu điểm, gộp PDF bài chấm cả phòng sắp xếp
  theo SBD tăng dần (scan lộn xộn vẫn trả đúng thứ tự SBD; trang
  REVIEW/trùng quét đóng dấu CHỜ DUYỆT/TRÙNG QUÉT xếp cuối, đủ số trang
  như file scan). Mặc định mẫu F; mẫu khác truyền
  `geo="mau-phieu/hinh_hoc_<mẫu>.json"` (hoặc `load_geo(...)`) — đã tích hợp
  và kiểm chứng vẽ khoanh/dấu điểm trên mẫu M.2025.40.8.6 (phiếu giả lập
  12/4/6, 8,50 điểm, khoanh khớp từng ô; hồi quy mẫu F không đổi). Số câu
  vượt sức chứa mẫu thì báo lỗi, không vẽ sai.
- `sheet_f_geometry.js` — hình học mẫu F (phiếu gốc Bộ 2025) trích từ TCV Mark.
- `mau-phieu/hieu_chuan_mau.py` — hiệu chuẩn hình học mẫu phiếu mới từ PDF
  mẫu trắng (trích tâm ô tô từ vector, gom theo khung hộp in sẵn, đối chiếu
  tổng số ô với sức chứa; lệch là dừng báo lỗi). JSON xuất kèm
  `stamp_mm`/`stamp_style` — vị trí/kiểu dấu điểm xử lí sẵn cho từng mẫu,
  `ve_bai_cham.py` đọc trực tiếp từ JSON.
- Mẫu **mã đề 4 số** đã hiệu chuẩn sẵn (Owner chốt phạm vi 20/12/2026; các
  mẫu M.2025 còn lại trong thư mục gốc là mã đề 3 số, ngoài phạm vi):

  | Mẫu | Sức chứa I/II/III | SBD | JSON hình học | Dấu điểm |
  |---|---|---|---|---|
  | M.2025.40.8.6 SBD 8 (Color + BW dùng chung, hình học trùng tuyệt đối) | 40/8/6 | 8 số | `mau-phieu/hinh_hoc_M2025_40_8_6.json` | hộp đỏ (14; 6,5)–(53; 19,5) mm góc trên-trái |
  | CV1239 (TN Maker) | 40/8/6 | 8 số | `mau-phieu/hinh_hoc_CV1239.json` | ghi vào ô "Điểm" có sẵn (18; 39)–(53; 53) mm, không đóng hộp đỏ |

  Bản SBD 8 số (cập nhật 01/04/2025) là bản mới nhất, Owner chốt chỉ giữ
  bản này; bản cũ SBD 6 số (17/02/2025) không dùng nữa. Ảnh overlay/crop
  kiểm chứng từng mẫu ở `mau-phieu/kiem-chung/`.

Thư mục Drive làm việc: "TCV Mark — Chấm lô", mỗi đợt một thư mục con
`YYYY-MM-DD — Tên đợt` chứa `anh/`, `dap-an.xlsx`, `danh-sach.xlsx`,
`de-thi.pdf` (nếu có), kết quả trả về cùng thư mục.

Quy tắc của Owner (20/12/2026): mỗi khi chốt thiết kế/quy trình/công cụ mới
xong, cập nhật tất cả lên repo GitHub này để chuyển tài khoản Muse khác vẫn
làm tiếp được.

Đợt thật đầu tiên (phúc khảo Toán 12 HK1, 25/12/2026) đã chốt trọn 8/8 bài;
bài học về logo app quét khi căn phiếu, ghi lại Excel bằng LibreOffice và
xử lí lệch mã đề viết tay/ô tô ghi ở cuối `QUY_TRINH_CHAM_LO.md`.
