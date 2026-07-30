# Hướng dẫn chạy ứng dụng Login Dashboard

## Yêu cầu
- Python 3.10+
- Virtual environment đã được tạo ở thư mục: `C:\Users\trung\Downloads\dhkg_dashboard\venv`

## Cài đặt dependency
Mở terminal ở thư mục dự án và chạy:

```powershell
C:\Users\trung\Downloads\dhkg_dashboard\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Chạy ứng dụng
Từ thư mục dự án:

```powershell
cd C:\Users\trung\Downloads\dhkg_dashboard\dhkg_dashboard
C:\Users\trung\Downloads\dhkg_dashboard\venv\Scripts\python.exe -m streamlit run login.py --server.headless true --server.port 8506 --server.address 0.0.0.0
```

## Tài khoản mặc định
- Admin:
  - Username: `admin`
  - Password: `admin123`
- User mẫu:
  - `vnkgu` / `123456`
  - `etugi` / `123456`
  - `lvc` / `123456`
  - `vahcp` / `123456`

## Chức năng chính
- Đăng nhập
- Đổi mật khẩu
- Quản lý user
- Quản lý site
- Xem dashboard theo site

## Lưu ý
- Nếu database cũ còn bảng `users` hoặc `sites` với cột `port`, app sẽ tự migrate sang schema mới khi khởi động.
- Nếu app đang chạy trên cổng 8506, hãy dừng tiến trình cũ trước khi chạy lại.
