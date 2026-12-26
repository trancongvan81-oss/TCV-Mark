# Quy trình chấm lô scan + Drive — TCV Mark

Thiết kế chốt với Owner ngày 20/12/2026; sáu bước chặn lỗi bổ sung chốt cùng
ngày. Nền thực tế: Owner đã chạy quy trình này trên một tài khoản Muse khác
ngày 19/12/2026 — test 5 bài chuẩn 100%, rồi chấm 529 bài toàn trường, kết
quả ổn. Phiếu scan bằng điện thoại nhưng phẳng, chuẩn đẹp là đủ; không cần
máy scan nạp giấy.

## Nguyên tắc bất biến

1. **Chính xác tuyệt đối trước, tốc độ sau.** Rà soát toàn bộ, đối chiếu 1-1
   từng ô tô là yêu cầu bắt buộc, không phải tùy chọn.
2. **Đọc theo độ đậm tương đối** trong cùng phiếu/hàng, không dùng ngưỡng
   tuyệt đối. Tô mờ do chì mờ thì cả phiếu mờ đều — ô được tô vẫn đậm nhất
   trong nhóm. Tẩy chưa sạch thì vết tẩy mờ hẳn so với các ô tô thật rất rõ —
   không tính là tô. Chỉ gắn cờ khi hai ô trong một nhóm đậm ngang nhau thật
   (tô hai ô) hoặc mơ hồ ngay cả so với mức đậm của chính phiếu đó.
3. **Fail-closed mã đề:** mã đề không đủ 4 số hoặc không có trong file đáp án
   thì chặn, không chấm, vào danh sách REVIEW. Không chấm bằng mã gần giống.
4. **Ảnh scan là hồ sơ:** lưu cùng kết quả trên Drive, chấm lại/phúc khảo
   đối chiếu được bất cứ lúc nào.
5. **Không tự sửa dữ liệu của học sinh.** Mọi lệch lạc (chữ viết tay khác ô
   tô, SBD ngoài danh sách…) đều gắn cờ để Owner quyết.

## Sáu đường lỗi và bước chặn (chốt 20/12/2026)

Hai lượt đọc + đối chiếu 1-1 bắt lỗi đọc ngẫu nhiên và lỗi cấu trúc, nhưng
còn các đường sau — mỗi đường một bước chặn bắt buộc:

1. **Hai lượt đọc sai giống hệt nhau** (cùng hệ thống thị giác, lỗi có thể
   trùng): lượt đọc hai đọc trên **ảnh cắt từng vùng phóng to** thay vì cả
   phiếu để lỗi khó trùng; mọi ô mờ/mơ hồ/lệch hai lượt qua **lượt đọc ba
   phóng đại riêng vùng ô** phân xử trước khi gắn cờ Owner.
2. **Đáp án sai từ nguồn** (sai một câu/lệch mã thì cả lô sai đều, không
   bước đọc nào phát hiện): Owner gửi kèm đề thì trợ lý **giải kiểm chứng
   đáp án độc lập trước khi chấm**; sau khi chấm **rà bất thường thống kê**
   (sheet Bất thường): mã đề trung bình thấp hơn trung bình chung từ 1,5
   điểm (mã có từ 10 bài) hoặc câu tỉ lệ đúng dưới 5% (lô từ 20 bài) thì
   dừng, kiểm tra đáp án/mã trước khi chốt kết quả.
3. **Thiếu hoặc thừa phiếu:** **đối chiếu số lượng** với danh sách thí sinh
   từng phòng — SBD trong danh sách không có phiếu, phiếu SBD ngoài danh
   sách — báo cáo đủ trước khi chấm. **Học sinh vắng** (Owner chốt
   20/12/2026): SBD có trong danh sách nhưng không có phiếu thì điểm **-1**,
   trạng thái VẮNG trong Excel (không tính vào điểm trung bình/phổ điểm),
   và **chèn một bài trắng đóng dấu điểm -1** vào đúng vị trí SBD trong PDF
   bài chấm — PDF đủ một trang cho mỗi học sinh trong danh sách. Phiếu **quét hai lần**: trùng SBD mà
   đáp án giống hệt từng ô thì chỉ chấm một bản, bản trùng bỏ qua ghi rõ
   trong kết quả (kinh nghiệm đợt 529 bài của Owner); trùng SBD mà đáp án
   khác nhau thì cả nhóm REVIEW để Owner quyết.
4. **Học sinh tô sai SBD/mã đề của chính mình:** **đối chiếu chữ viết tay**
   trên phiếu (SBD viết tay, mã đề viết tay, họ tên) với ô tô và danh sách;
   lệch là gắn cờ REVIEW, Owner quyết.
5. **Lỗi hệ thống không tự lộ:** **phiếu kiểm chứng mỗi đợt** — gài vài
   phiếu biết trước điểm vào lô (như 5 bài test trước đợt 529 bài), khai
   trong cấu hình đợt; điểm chấm ra lệch kì vọng là dừng cả đợt tìm nguyên
   nhân, không giao kết quả.
6. **Ảnh scan kém:** **QC ảnh đầu vào** — ảnh mờ, nghiêng, mất góc phiếu,
   độ phân giải thấp thì yêu cầu scan lại ngay từ đầu, không đọc cố.

Không bước nào chứng minh được 100% tuyệt đối; sáu bước trên đóng từng đường
lỗi đã biết, phiếu kiểm chứng và rà bất thường là chuông báo nếu rủi ro còn
lại xảy ra.

## Luồng một đợt chấm

1. **Owner scan + up Drive.** Phiếu phẳng, rõ nét, một phiếu một ảnh
   (JPG/PNG) hoặc PDF nhiều trang (mỗi trang một phiếu). Up vào thư mục đợt
   trên Drive (quy ước mục dưới), kèm file đáp án Excel, danh sách thí sinh
   Excel và đề thi nếu có. Báo trợ lý tên đợt.
2. **QC ảnh + nạp đáp án.** Trợ lý tải xuống, QC từng ảnh (mờ/nghiêng/mất
   góc/nhỏ thì báo scan lại), nạp đáp án cả hai chuẩn TN Maker (sheet
   `BTPRO`) và TCV (một sheet, ba khối). Cấu trúc số câu suy từ hình dạng
   giá trị; lệch cấu trúc giữa các mã thì dừng và báo, không tự đoán. Có đề
   kèm theo thì giải kiểm chứng đáp án độc lập ở bước này.
3. **Đọc lượt 1.** Trợ lý đọc từng phiếu trên ảnh toàn phiếu: SBD, mã đề,
   Phần I, Phần II từng ý, Phần III từng chữ số, kèm SBD/mã đề/họ tên viết
   tay. Ghi `pass1.json`.
4. **Đọc lượt 2 độc lập, khác cách nhìn.** Lượt hai không nhìn kết quả lượt
   một và đọc trên ảnh cắt từng vùng phóng to (SBD/mã đề, Phần I, Phần II,
   Phần III), chia việc song song theo nhóm phiếu. Ghi `pass2.json`.
5. **Đối chiếu 1-1 + kiểm cấu trúc + đối chiếu số lượng**
   (`cham_lo.py compare`):
   - So từng ô: SBD, mã đề, chữ viết tay, từng câu/ý/chữ số. Lệch ô nào,
     phiếu đó REVIEW.
   - SBD đủ 8 số, thuộc danh sách thí sinh; trùng SBD giống hệt đáp án thì
     chỉ chấm một bản (bản trùng ghi TRÙNG QUÉT), trùng SBD khác đáp án thì
     cả nhóm REVIEW.
   - Mã đề đủ 4 số và thuộc file đáp án (fail-closed).
   - Chữ viết tay lệch ô tô → REVIEW, Owner quyết.
   - Báo cáo thiếu phiếu/thừa phiếu so với danh sách.
   - Ghi chú không chặn chấm: tô hai ô, bỏ trống, Phần II ý bỏ trống/tô cả
     hai, Phần III không đọc thành số — vẫn chấm, ghi rõ trong kết quả.
6. **Lượt đọc ba phân xử.** Ô lệch hai lượt hoặc mờ/mơ hồ: cắt phóng đại
   riêng vùng ô, đọc lại lần ba. Phân xử được thì sửa bản đọc và ghi rõ lí
   do; vẫn mơ hồ thì giữ REVIEW kèm ảnh cắt cho Owner.
7. **Chấm điểm + rà bất thường** (`cham_lo.py score`): sheet
   Kết quả (STT, SBD, họ tên, lớp, phòng, mã đề, điểm từng phần, tổng,
   trạng thái, ghi chú), sheet Thống kê (phổ điểm + biểu đồ, trung bình, xếp
   loại), sheet Rà soát (phiếu REVIEW + từng ô lệch), sheet Bất thường
   (phiếu kiểm chứng, trung bình theo mã đề, tỉ lệ đúng theo câu, cảnh
   báo). Phiếu kiểm chứng lệch điểm hoặc có cảnh báo bất thường thì dừng,
   kiểm tra trước khi giao. File Excel ghi lại bằng LibreOffice để Excel
   thật mở không báo recover.
8. **Ảnh bài chấm trả học sinh** (`ve_bai_cham.py`, Owner chốt 20/12/2026):
   khoanh xanh ô tô đúng, khoanh đỏ ô tô sai, tô vàng ô đáp án đúng lẽ ra
   phải tô (Phần II từng ý; Phần III đóng khung xanh/đỏ quanh khối câu, câu
   sai gắn nhãn vàng đáp án đúng); **dấu điểm mực đỏ ở khoảng trống góc
   trên-trái cạnh tiêu đề phiếu**, sát mép trên — tổng điểm chữ lớn, điểm
   ba phần chữ nhỏ — không đè nội dung nào, giữ nguyên kích thước trang.
   Một thiết kế duy nhất cho cả hai cách scan: phiếu rời từng file hay cả
   phòng một file PDF nhiều trang đều đóng dấu theo từng trang; trả **một
   PDF bài chấm sắp xếp theo SBD tăng dần** (Owner chốt 20/12/2026: scan
   không đúng thứ tự vẫn trả đúng thứ tự SBD; trang REVIEW/trùng quét đóng
   dấu CHỜ DUYỆT/TRÙNG QUÉT xếp cuối PDF, đủ số trang như file scan) kèm
   ảnh lẻ từng bài đặt tên theo SBD trong thư mục `bai-cham/`. Vị trí khoanh căn theo hình học mẫu
   phiếu + bốn ô vuông góc; mẫu F/T/M/E đã có hình học sẵn, mẫu mới hiệu
   chuẩn một lần từ một phiếu mẫu trắng rồi dùng lại. `ve_bai_cham.py` nạp
   hình học mẫu mới từ JSON hiệu chuẩn (`geo="mau-phieu/hinh_hoc_<mẫu>.json"`),
   JSON kèm `stamp_mm`/`stamp_style` nên dấu điểm tự đúng vị trí từng mẫu;
   số câu vượt sức chứa mẫu thì dừng báo lỗi. Mẫu **mã đề 4 số** đã hiệu
   chuẩn sẵn 20/12/2026 (Owner chốt phạm vi; mẫu M.2025 mã đề 3 số ngoài
   phạm vi): M.2025.40.8.6 SBD 8 số Color/BW dùng chung
   `hinh_hoc_M2025_40_8_6.json` (bản cập nhật mới nhất 01/04/2025; bản cũ
   SBD 6 số Owner chốt không dùng) — đóng hộp đỏ
   (14; 6,5)–(53; 19,5) mm góc trên-trái cạnh tiêu đề; CV1239
   (`hinh_hoc_CV1239.json`) ghi điểm vào ô "Điểm" có sẵn
   (18; 39)–(53; 53) mm, không đóng hộp đỏ. Đã kiểm chứng overlay tâm ô +
   vẽ thử dấu điểm từng mẫu (`mau-phieu/kiem-chung/`).
9. **Owner duyệt REVIEW.** Phiếu REVIEW chưa có điểm. Trợ lý gửi danh sách
   kèm ảnh cắt vùng lệch; Owner quyết, sửa bản đọc rồi chấm lại riêng các
   phiếu đó, vẽ lại trang bài chấm và đưa trang đó về đúng vị trí SBD
   trong PDF cả phòng (không để ở cuối như lúc CHỜ DUYỆT).
10. **Lưu hồ sơ.** Ảnh scan + đáp án + danh sách + Excel kết quả + PDF/ảnh
    bài chấm + hai file đọc JSON nằm cùng thư mục đợt trên Drive.

## Quy ước thư mục Drive

```
TCV Mark — Chấm lô/
  2026-12-20 — Toán 12 HK1/        (một thư mục cho một đợt)
    anh/                            ảnh scan từng phiếu
    dap-an.xlsx                     file đáp án
    danh-sach.xlsx                  danh sách thí sinh (nếu có)
    de-thi.pdf                      đề thi để kiểm chứng đáp án (nếu có)
    ket-qua.xlsx                    trợ lý trả về đây
```

## Cấu hình điểm mặc định

- Phần I: tổng 3 điểm chia đều số câu (12 câu → 0,25/câu).
- Phần II: 1 điểm/câu, thang Bộ theo số ý đúng: 0 ý = 0; 1 ý = 0,1;
  2 ý = 0,25; 3 ý = 0,5; 4 ý = 1.
- Phần III: tổng 3 điểm chia đều số câu (6 câu → 0,5/câu); so theo giá trị
  thập phân chính xác (2,8 = 2,80; −0 = 0).
- Phiếu kiểm chứng khai trong cấu hình đợt: `"control": {"<SBD>": <điểm kì vọng>}`.
- Đề khác cấu trúc/điểm (Lí/Hoá/Sinh 18/4/6, PV điểm riêng từng mã…) thì
  khai báo cấu hình riêng cho đợt trước khi chấm, không tự suy.

## Schema file đọc (pass1.json / pass2.json)

Mỗi phiếu một object:

```json
{"file": "phieu-a.jpg", "sbd": "12345678", "ma_de": "1201",
 "sbd_tay": "12345678", "ma_de_tay": "1201", "ho_ten_tay": "Nguyễn Văn A",
 "p1": ["C", "A", null, "AC"],
 "p2": [["D", "S", "D", "S"]],
 "p3": ["20", "-1,5", null]}
```

- `p1`: chữ cái được tô; `null` bỏ trống; hai chữ cái ("AC") tô hai ô.
- `p2`: mỗi ý "D" (Đúng) / "S" (Sai) / "-" (bỏ trống) / "X" (tô cả hai).
- `p3`: chuỗi số đọc được; `null` bỏ trống.
- `sbd_tay` / `ma_de_tay` / `ho_ten_tay`: chữ viết tay, `null` nếu không ghi.

## Công cụ

`cham_lo.py` (cùng thư mục này): `key` nạp đáp án, `qc` kiểm ảnh đầu vào,
`compare` đối chiếu 1-1 + kiểm cấu trúc + đối chiếu số lượng + chữ viết tay,
`score` chấm + xuất Excel + rà bất thường + kiểm phiếu kiểm chứng.
`ve_bai_cham.py`: vẽ ảnh bài chấm (khoanh xanh/đỏ/vàng + dấu điểm mực đỏ góc
trên-trái) và gộp PDF cả phòng. Việc đọc ảnh do trợ lý làm hai lượt độc lập
khác cách nhìn, lượt ba phân xử ô mơ hồ; script lo phần máy móc để không sai
số học.

**Mẫu phiếu nào cũng chấm được:** việc đọc bằng mắt theo độ đậm tương đối
không phụ thuộc mẫu phiếu — chỉ cần khai cấu trúc đề của đợt (số câu từng
phần, điểm từng phần). Phần vẽ khoanh cần hình học mẫu: F/T/M/E đã có sẵn
trong TCV Mark; mẫu mới gửi kèm một phiếu mẫu trắng, hiệu chuẩn vị trí ô một
lần rồi dùng lại cho mọi đợt sau.

## Thử nghiệm đầu tiên (20/12/2026)

Ba phiếu test phiếu F mã 1201 (đáp án Toán 12 HK1): hai lượt đọc mù khớp
100% từng ô; phiếu đúng hết ra 10,00; phiếu lỗi tô chủ ý ra 8,50
(2,50 · 3,50 · 2,50) kèm ghi chú tô hai ô/bỏ trống; phiếu mã 9999 bị chặn
fail-closed vào REVIEW. Khớp toàn bộ điểm kì vọng tính tay trước.

## Phúc khảo và bài học đợt thật đầu tiên (25/12/2026)

Đợt thật đầu tiên là phúc khảo Toán 12 HK1: Owner gửi danh sách + đáp án
toàn khối nhưng chỉ giao chấm các bài phúc khảo (7 PDF theo phòng, 8 bài)
— chỉ chấm đúng phần được giao, không tự mở rộng ra cả đợt. Cả 8 bài chốt
điểm sau hai lượt đọc 1-1 và phân xử ô mơ hồ; xuất kết quả **theo số phòng
tăng dần, trong phòng SBD từ bé tới lớn** (cả Excel lẫn PDF bài chấm) khi
Owner yêu cầu thứ tự đó.

Ba bài học bắt buộc áp dụng từ nay:

1. **Logo app quét ở góc ảnh** (CamScanner...) là khối đen vuông, khâu căn
   phiếu theo 4 ô vuông góc dễ bắt nhầm logo thay ô vuông góc phiếu, làm
   lệch toàn bộ vòng khoanh. `detect_corners` trong `ve_bai_cham.py` đã sửa:
   chỉ lấy ứng viên sát hai mép trái/phải của phiếu rồi chọn y cực trị mỗi
   bên. Vẽ xong vẫn phải kiểm mắt một trang trước khi giao.
2. **Excel giao Owner phải ghi lại bằng LibreOffice ra thư mục/tên khác**
   rồi mới đổi tên giao; ghi đè cùng tên/thư mục khiến bước chuyển đổi bị bỏ
   qua lặng lẽ, file vẫn là bản openpyxl và Excel thật báo recover. Kiểm
   chứng file cuối là bản ghi lại (ví dụ có `xl/sharedStrings.xml`) và đọc
   lại dữ liệu trước khi giao.
3. **Lệch mã đề viết tay/ô tô đưa Owner quyết kèm điểm cả hai phương án**,
   không tự sửa: ca tô 1111/viết tay 1222 chấm theo mã viết tay sau khi đối
   chiếu đáp án khớp; ca số viết tay nhìn giống số khác (4 giống 9) Owner
   đọc lại là căn cứ chốt. Ô mơ hồ chênh điểm (chấm nhỏ ở ô dấu trừ) cũng
   trình ảnh phóng to so sánh và để Owner quyết.
