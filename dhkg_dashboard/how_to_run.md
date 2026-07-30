# Hướng dẫn chạy DHKG Dashboard

Dashboard chạy trên cổng **8506**. Có hai cách triển khai:

---

## Cách 1: Chạy với Python venv (khuyến nghị cho dev / test)

### Yêu cầu
- Python 3.13 trở lên

### Các bước

```bash
# 1. Tạo môi trường ảo
python3.13 -m venv venv

# 2. Kích hoạt (Linux / macOS)
source venv/bin/activate

# 2b. Kích hoạt (Windows)
# venv\Scripts\activate

# 3. Cài đặt dependencies
pip install -r requirements.txt

# 4. Khởi động
streamlit run app.py
```

Truy cập: **http://localhost:8506**

> Port 8506 được cấu hình trong `.streamlit/config.toml`.

---

## Cách 2: Chạy với Docker (khuyến nghị cho production)

### Yêu cầu
- Docker Engine đã cài đặt và đang chạy

### Tùy chọn A — Dùng script tự động (nhanh nhất)

```bash
chmod +x run_docker.sh
./run_docker.sh
```

Script sẽ tự dừng container cũ (nếu có), build image mới, và khởi động lại.

### Tùy chọn B — Chạy thủ công

**Build image:**

```bash
docker build -t dhkg_dashboard:latest .
```

**Khởi động container:**

```bash
docker run -d \
  --name dhkg_dashboard \
  --restart unless-stopped \
  -p 8506:8506 \
  dhkg_dashboard:latest
```

**Kiểm tra container:**

```bash
docker ps
docker logs -f dhkg_dashboard
```

**Dừng container:**

```bash
docker stop dhkg_dashboard
```

Truy cập: **http://localhost:8506** (hoặc thay `localhost` bằng IP của server)

### Tùy chọn C — Docker Compose

Tạo file `docker-compose.yml` cùng thư mục:

```yaml
version: '3.8'
services:
  dhkg_dashboard:
    build: .
    container_name: dhkg_dashboard
    restart: unless-stopped
    ports:
      - "8506:8506"
```

```bash
docker-compose up -d
docker-compose logs -f
```

---

## Lưu ý

- **API endpoint** được cấu hình cứng trong `data_loader.py` (dòng 35). Nếu triển khai ở môi trường khác, cập nhật URL tại đây.
- Khi chạy lần đầu, app sẽ tải dữ liệu 1 năm từ API — có thể mất vài giây.
- Dữ liệu được cache 30–60 giây và tự động refresh mỗi 60 giây.
