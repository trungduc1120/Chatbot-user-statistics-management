# Hướng dẫn đóng gói Zip & Triển khai Docker (Deployment Guide)

Tài liệu này hướng dẫn cách nén các file nguồn của ứng dụng thành file Zip và triển khai lên máy chủ (Server) bằng Docker hoặc Docker Compose.

---

## 1. Hướng dẫn đóng gói Zip (Những file cần nén)

Khi nén dự án để đưa lên Server, bạn **chỉ cần nén thư mục `dhkg_dashboard`** (hoặc các file bên trong thư mục này). 

### Các file/thư mục CẦN CÓ trong file Zip:
- `login.py` (File chạy chính)
- `charts.py`
- `data_loader.py`
- `data_processor.py`
- `app.py`
- `styles/` (Thư mục chứa CSS)
- `.streamlit/` (Cấu hình Streamlit)
- `requirements.txt` (Danh sách thư viện Python)
- `Dockerfile` (File định nghĩa Container)
- `docker-compose.yml` (File cấu hình chạy Docker Compose)
- `run_docker.sh` (Script chạy tự động trên Linux)
- `users.db` (Cơ sở dữ liệu người dùng & site hiện tại)

> ⚠️ **LƯU Ý QUAN TRỌNG**: Không đưa thư mục `venv/` hoặc `__pycache__/` vào file Zip vì chúng rất nặng và sẽ được Docker tự tạo lại tự động trong môi trường container.

---

## 2. Các cách chạy Docker trên Server

Sau khi giải nén file Zip trên máy chủ Linux/VPS, bạn có thể triển khai theo 2 cách sau:

### Cách 1: Sử dụng Docker Compose (Khuyên dùng - Đơn giản nhất)
Chạy lệnh sau tại thư mục chứa file `docker-compose.yml`:

```bash
# Khởi chạy ứng dụng ngầm (Background)
docker compose up -d --build
```

Để dừng ứng dụng:
```bash
docker compose down
```

Xem log ứng dụng real-time:
```bash
docker compose logs -f
```

---

### Cách 2: Sử dụng file script `run_docker.sh`
Cấp quyền thực thi và chạy script:

```bash
chmod +x run_docker.sh
./run_docker.sh
```

---

### Cách 3: Chạy bằng lệnh Docker thủ công

```bash
# 1. Build Docker image
docker build -t dhkg_dashboard:v1.0 .

# 2. Chạy container ngầm với mount database để không mất dữ liệu
docker run -d \
  --name dhkg_dashboard \
  --restart unless-stopped \
  -p 8506:8506 \
  -v $(pwd)/users.db:/app/users.db \
  dhkg_dashboard:v1.0
```

---

## 3. Kiểm tra ứng dụng sau khi triển khai
Sau khi chạy thành công, truy cập ứng dụng trên trình duyệt qua địa chỉ:
👉 **`http://<IP_MAY_CHU_CUA_BAN>:8506`**
