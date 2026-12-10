# Hướng dẫn cài đặt Sao lưu online — TCV Mark 1.1

Tính năng này lưu bài chấm, đáp án và danh sách lớp lên Google Sheet và Google
Drive **của chính thầy/cô** (qua Apps Script do thầy/cô tự tạo). Không có tài
khoản Google thì không dùng được tính năng này — app vẫn chấm bài offline
bình thường, không ảnh hưởng gì.

## 1. Chuẩn bị (làm một lần, khoảng 5 phút, nên làm trên máy tính)

1. Mở **Google Drive** (drive.google.com) bằng tài khoản Google của thầy/cô.
2. Bấm **Mới → Thêm → Google Apps Script**. Một tab soạn code mở ra.
3. Xoá hết nội dung mặc định trong file `Code.gs`, dán toàn bộ nội dung file
   **`Code.gs` kèm theo bản này** vào, bấm **Lưu** (biểu tượng đĩa mềm).
4. **Đổi mật khẩu:** trong file vừa dán, tìm dòng
   `var TOKEN_MAC_DINH = 'tcvmark123';`
   Đổi `tcvmark123` thành mật khẩu riêng của thầy/cô (chữ + số, không dấu,
   không khoảng trắng, ví dụ `ChamBai2026`). Mật khẩu này dùng chung cho mọi
   máy của thầy/cô. Bấm **Lưu** lại.
5. Bấm **Deploy → New deployment** (Triển khai → Lượt triển khai mới).
   - Bấm biểu tượng bánh răng bên cạnh "Select type" → chọn **Web app**.
   - **Execute as:** chọn **Me** (chính tôi).
   - **Who has access:** chọn **Anyone** (bất kỳ ai).
   - Bấm **Deploy**. Google có thể hỏi quyền truy cập Drive/Sheet — bấm
     **Authorize** (Cho phép) và chọn đúng tài khoản.
   - Sao chép **Web app URL** — địa chỉ kết thúc bằng `/exec`
     (ví dụ: `https://script.google.com/macros/s/AKfy.../exec`).

> Nếu sau này thầy/cô sửa `Code.gs` (ví dụ đổi mật khẩu), phải **Deploy →
> Manage deployments → bấm cây bút (Edit) → Version: New version → Deploy**
> thì địa chỉ /exec mới nhận code mới.

## 2. Kết nối trong app TCV Mark

1. Mở app TCV Mark trên điện thoại (bản 1.1 trở lên).
2. Ở **trang chủ**, kéo xuống cuối danh sách, bấm nút **☁ Sao lưu online**.
3. Dán **địa chỉ /exec** vừa sao chép + nhập **mật khẩu** đã đặt.
4. Bấm **Kết nối và đồng bộ ngay**.
   - Hiện "Đã đồng bộ lên Drive." là xong. App sẽ tự đồng bộ khoảng 20 giây
     sau mỗi lần chấm bài, đổi đáp án, thêm/xoá đợt.
   - Nếu báo "Sai mật khẩu": kiểm tra lại mật khẩu trong `Code.gs` (phải
     deploy lại bản mới sau khi đổi mật khẩu).
   - Nếu báo "Không kết nối được Apps Script": kiểm tra địa chỉ /exec có
     đúng không (phải kết thúc bằng `/exec`), máy có mạng không.

## 3. Dùng trên máy thứ hai / máy mới

1. Trên máy mới, mở app TCV Mark, vào trang chủ → **☁ Sao lưu online** →
   nhập cùng địa chỉ /exec + mật khẩu → **Kết nối và đồng bộ ngay**.
2. Bấm **Tải lại từ Drive** (bấm 2 lần để xác nhận) — toàn bộ đợt chấm,
   đáp án, danh sách lớp và kết quả sẽ tải về máy mới.
3. Từ đó hai máy tự đồng bộ hai chiều: chấm trên máy nào, máy kia tự nhận.

## 4. Xem dữ liệu trên Google Sheet / Drive

- Mở Google Drive → tìm file **`TCV Mark - Dữ liệu đồng bộ`** (Spreadsheet):
  mỗi đợt chấm có 1 sheet bảng điểm dễ đọc (đúng thứ tự cột kết quả trong app),
  kèm danh sách thí sinh ở cuối mỗi sheet.
- Mở Google Drive → tìm thư mục **`TCV Mark - Ảnh bài thi`**: ảnh bài thi
  (nếu bật "Đồng bộ cả ảnh bài thi").

## 5. Bảo mật — đọc kỹ

- **Ai có địa chỉ /exec và mật khẩu đều xem/sửa được dữ liệu.** Giữ kín như
  mật khẩu, không gửi cho người khác, không đăng lên nhóm chat.
- Dữ liệu nằm trên tài khoản Google của thầy/cô, không qua máy chủ của tác giả.
- Muốn đổi mật khẩu: sửa `TOKEN_MAC_DINH` trong `Code.gs` rồi deploy bản mới
  (mục 1, lưu ý cuối). Sau đó nhập mật khẩu mới vào app trên từng máy.

## 6. Ngắt kết nối / tắt đồng bộ

- Trong hộp thoại Sao lưu online, bấm **Ngắt kết nối** (bấm 2 lần). Dữ liệu
  trên máy vẫn còn nguyên, chỉ dừng đồng bộ.
- Muốn tắt ảnh mà vẫn đồng bộ điểm: bỏ chọn **"Đồng bộ cả ảnh bài thi"**.

## 7. Giới hạn cần biết

- Một lần đồng bộ chạy tối đa 6 phút (giới hạn của Apps Script). Đợt 500 bài
  + nhiều ảnh có thể mất một lúc; nếu báo lỗi timeout, app sẽ tự thử lại
  lần sau — dữ liệu trên máy không mất.
- Xoá đợt/bài trên máy thì cloud không xoá theo (đề phòng xoá nhầm); sheet
  bảng điểm của đợt đã xoá vẫn còn trên Google Sheet.
- Mất mạng: app vẫn chấm bài bình thường; có mạng lại app tự đồng bộ.
