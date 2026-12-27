# Cecilia trên VPS

Bản Linux chạy lệnh Discord và nhắc lịch MyDay. Không nhận tin nhắn thường. /ask và /chat chỉ báo AI đang tắt, không chuyển nội dung cho AI. Lệnh tra nhạc có thể gửi từ khóa đến dịch vụ danh mục. Lệnh voice không nghe hay chào. Khả năng phát phụ thuộc bộ nhớ, giới hạn lưu lượng và kết nối UDP của VPS.

## Chuẩn bị

Dùng Linux x86-64 có systemd hỗ trợ LoadCredential, tài khoản thường có user manager và Linger=yes để chạy sau khi đăng xuất, Python 3.11–3.13 có venv, tar, xz, CA certificates và mạng ra Discord. Kiểm tra trước khi chuyển bot. Không đưa token, cấu hình hay cơ sở dữ liệu vào Git.

Từ repo dùng `python VPS/build.py Cecilia-VPS.tar.gz` trong windows. Giải nén gói vào thư mục nhà của tài khoản Linux, không ghi đè bản cũ. Trong ~/cecilia chạy `python3 setup.py install` rồi `python3 setup.py configure` qua SSH riêng tư. Token nằm ngoài mã nguồn, trong tệp riêng của tài khoản Linux và được cấp cho tiến trình qua systemd. Người quản trị VPS có thể truy cập dữ liệu máy chủ.

## Chuyển phiên

Sao lưu SQLite bằng API backup trước khi chuyển. Nếu được chủ lịch đồng ý, chuyển desktop.sqlite và reminders.sqlite qua SSH vào ~/.local/share/cecilia/CeciliaMyDay khi cả hai bot đều dừng. Không tự đồng bộ ngược với Windows. Nếu bỏ qua, lịch VPS bắt đầu trống. Không sao chép tệp DPAPI.

Tắt tự khởi động bot Windows trước khi vận hành lâu dài. Chạy `systemctl --user enable --now cecilia`. Kiểm tra `systemctl --user status cecilia`, `journalctl --user -u cecilia -n 20`, /calendar và một nhắc thử trước khi tắt máy. Đăng xuất SSH, kết nối lại và kiểm tra lần nữa. Nếu lỗi, dùng `systemctl --user disable --now cecilia` trước khi bật lại bot Windows. Giữ lại các thay đổi lịch mới trên VPS.

Với KmerHosting Free, kiểm tra hạn mức và đăng nhập SSH hoặc mở trang máy chủ mỗi tháng theo https://kmerhosting.com/docs/services/free-vps.
