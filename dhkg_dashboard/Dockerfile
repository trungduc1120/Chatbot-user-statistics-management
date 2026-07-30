# Sử dụng base image Python 3.13 slim (nhẹ, ổn định)
FROM python:3.13-slim-bookworm

# Thiết lập working directory
WORKDIR /app

# Cài đặt các dependencies hệ thống cần thiết (nếu app dùng plotly, pandas... thì cần)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy file requirements trước để cache layer pip install
COPY requirements.txt .

# Cài đặt dependencies Python
RUN pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ code còn lại vào container
COPY . .

# Expose port mặc định của Streamlit
EXPOSE 8506

# Chạy Streamlit khi container start
# --server.port=8506: port bên trong container
# --server.address=0.0.0.0: lắng nghe tất cả IP (bắt buộc khi chạy trong Docker)
CMD ["streamlit", "run", "login.py", "--server.port=8506", "--server.address=0.0.0.0"]