# Đặc Tả Kiến Trúc Hệ Thống VAHCP Dashboard

## 1. Tổng Quan Hệ Thống

**VAHCP Dashboard** là một ứng dụng web phân tích và báo cáo, được xây dựng để theo dõi tương tác của người dùng với chatbot VAHCP. Hệ thống thu thập dữ liệu log từ API backend, xử lý, và hiển thị các chỉ số quan trọng (KPIs) cùng các biểu đồ xu hướng thông qua giao diện Streamlit.

Mục tiêu chính là cung cấp cái nhìn sâu sắc về hành vi người dùng, hiệu suất phản hồi của bot/nhân viên, và phân bố các loại ý định (intents) của khách hàng theo thời gian thực.

| Thuộc tính | Chi tiết |
| :--- | :--- |
| **Ngôn ngữ** | Python 3.x |
| **Framework UI** | Streamlit |
| **Xử lý dữ liệu** | Pandas |
| **Visualization** | Plotly |
| **Nguồn dữ liệu** | REST API (External JSON) |

---

## 2. Các Thành Phần Chính

Kiến trúc hệ thống được chia thành 4 lớp (layers) tách biệt:

### 2.1. Data Ingestion Layer (`data_loader.py`)
- **Trách nhiệm**: Kết nối tới API nguồn, tải dữ liệu, và chuẩn hóa sơ bộ.
- **Tính năng**:
    - Tự động tính toán khoảng thời gian tải dữ liệu (mặc định 1 năm trở về trước).
    - Xử lý phân trang (Pagination) tự động khi gọi API.
    - Mapping và chuẩn hóa các giá trị `intent` từ raw data sang các nhóm nghiệp vụ (Ví dụ: "buy" -> "Muốn mua hàng").
    - Xử lý các định dạng thời gian hỗn loạn (mixed datetime formats).

### 2.2. Data Processing Layer (`data_processor.py`)
- **Trách nhiệm**: Chuyển đổi dữ liệu thô thành các cấu trúc dữ liệu phục vụ báo cáo.
- **Tính năng**:
    - Lọc dữ liệu theo nhiều chiều: Khoảng thời gian, Loại ý định (Intent), Nền tảng (Platform).
    - Tính toán các chỉ số thống kê (Stats): Tổng tin nhắn, số user, thời gian phản hồi trung bình.
    - Aggregation: Tổng hợp dữ liệu theo ngày, tháng, giờ để vẽ biểu đồ.
    - Xử lý logic nghiệp vụ đặc thù (ví dụ: tính thời gian phản hồi dựa trên `time_answered` - `time_received`).

### 2.3. Visualization Layer (`charts.py`)
- **Trách nhiệm**: Tạo các biểu đồ trực quan từ dữ liệu đã xử lý.
- **Tính năng**:
    - Cung cấp các hàm vẽ biểu đồ chuyên biệt: Pie chart (phân bố), Bar chart (theo giờ/tháng), Line/Area chart (xu hướng).
    - Áp dụng theme và styling đồng nhất cho tất cả biểu đồ.
    - Mapping nhãn dữ liệu sang tiếng Việt (Localization).

### 2.4. Presentation Layer (`app.py`)
- **Trách nhiệm**: Kết nối các thành phần và hiển thị giao diện người dùng.
- **Tính năng**:
    - Quản lý trạng thái phiên làm việc (Session State).
    - Cấu hình Sidebar bộ lọc.
    - Caching dữ liệu (`@st.cache_data`) để tối ưu hiệu năng.
    - Tự động refresh dữ liệu định kỳ (Auto-refresh).

---

## 3. Pipeline Xử Lý Dữ Liệu

Luồng dữ liệu di chuyển qua hệ thống theo quy trình tuần tự sau:

1.  **Ingest**: `InteractionDataLoader` gọi API -> nhận JSON -> Chuyển thành Pandas DataFrame.
2.  **Clean & Normalize**:
    -   Chuẩn hóa `intent` (về các category chuẩn).
    -   Parse `time_received`, `time_answered` về dạng `datetime` object.
    -   Tính toán cột dẫn xuất: `day`, `hour`, `respond_time`.
3.  **Cache**: Dữ liệu sạch được lưu vào RAM thông qua cơ chế caching của Streamlit (TTL 30-60s).
4.  **Filter**: Dựa trên input từ UI, `InteractionDataProcessor` cắt (slice) DataFrame gốc.
5.  **Aggregate**: Tính toán các bảng phụ (summary tables) từ dữ liệu đã lọc (ví dụ: bảng đếm số lượng theo giờ).
6.  **Visualize**: `IntentCharts` nhận các bảng phụ và trả về đối tượng `plotly.graph_objects.Figure`.
7.  **Render**: `app.py` hiển thị các Figure lên trình duyệt.

---

## 4. Input/Output của Từng Giai Đoạn

| Giai đoạn | Input | Output | Mô tả |
| :--- | :--- | :--- | :--- |
| **1. API Fetching** | `start_date`, `end_date`, `page`, `limit` | JSON Response (List of Dicts) | Tải dữ liệu thô từ server. |
| **2. Data Loading** | JSON Response | `pd.DataFrame` (Raw) | Chuyển đổi format. |
| **3. Processing** | Raw DataFrame | Processed DataFrame | Có thêm cột `day`, `hour`, `intent` (normalized). |
| **4. User Filtering** | Processed DF, `filter_date`, `filter_intents` | Filtered DataFrame | Tập dữ liệu con thỏa mãn điều kiện lọc. |
| **5. Statistics** | Filtered DataFrame | `DashboardStats` Object | Các số liệu đơn: Tổng tin, Avg response time... |
| **6. Charting** | Aggregated DataFrames (Series/DF) | Plotly Figures | Các biểu đồ tương tác. |

---

## 5. Các Chế Độ Truy Vấn (Query Modes)

Hệ thống hoạt động chủ yếu ở chế độ **Client-Side Filtering** trên dữ liệu đã tải:

1.  **Initial Load (Deep Query)**:
    -   Khi khởi động, hệ thống tải toàn bộ dữ liệu của 1 năm qua từ API.
    -   Đây là tác vụ tốn kém nhất, kết quả được cache lại.

2.  **Interactive Filtering (In-Memory Query)**:
    -   Khi người dùng thay đổi ngày tháng hoặc loại intent trên Sidebar.
    -   Hệ thống **KHÔNG** gọi lại API. Thay vào đó, nó lọc trực tiếp trên DataFrame đã cache trong RAM.
    -   Tốc độ phản hồi gần như tức thời.

3.  **Auto Refresh (Background Update)**:
    -   Hệ thống sử dụng `streamlit_autorefresh` để reload lại trang sau mỗi interval (60s).
    -   Điều này kích hoạt lại việc kiểm tra cache, nếu cache hết hạn (TTL), API sẽ được gọi lại để lấy dữ liệu mới nhất.

---

## 6. Luồng Xử Lý Truy Vấn End-to-End

Dưới đây là kịch bản chi tiết khi một người dùng tương tác với hệ thống:

1.  **User Access**: Người dùng truy cập URL dashboard.
2.  **System Startup**:
    -   `main()` được gọi.
    -   Kiểm tra Cache: Nếu chưa có dữ liệu hoặc cache cũ -> Gọi `loader.load_and_process()`.
    -   Gọi API (xoay vòng phân trang cho đến khi hết dữ liệu).
3.  **Data Ready**: Dữ liệu 1 năm được nạp vào bộ nhớ.
4.  **Default View Display**:
    -   Hệ thống lấy ngày đầu/cuối của dữ liệu làm mặc định.
    -   Hiển thị Dashboard tổng quan với toàn bộ dữ liệu.
5.  **User Filtering Action**:
    -   Người dùng chọn khoảng ngày (ví dụ: "7 ngày qua") và chọn Intent là "Muốn mua hàng".
    -   Người dùng nhấn **"Áp dụng bộ lọc"**.
6.  **Filter Execution**:
    -   Streamlit rerun script.
    -   `processor.filter_by_date()` giữ lại dòng trong 7 ngày qua.
    -   `processor.filter_by_dimensions()` giữ lại dòng có intent="Muốn mua hàng".
7.  **Re-calculation**:
    -   Tính lại tổng tin nhắn, thời gian phản hồi trung bình chỉ cho các dòng đã lọc.
    -   Tạo lại biểu đồ xu hướng chỉ cho intent "Muốn mua hàng".
8.  **Update UI**: Giao diện cập nhật các con số và biểu đồ mới.

---

## 7. Yêu Cầu Môi Trường

| Mục | Yêu cầu |
| :--- | :--- |
| **Python** | 3.13 trở lên |
| **Hệ điều hành** | Linux, macOS, Windows (hoặc Docker) |
| **Kết nối mạng** | Cần truy cập được `https://admin.visedu.vn:18000` |

**Các thư viện chính (direct dependencies):**

| Package | Version | Vai trò |
| :--- | :--- | :--- |
| `streamlit` | 1.39.0 | Framework giao diện web |
| `streamlit-autorefresh` | 1.0.1 | Tự động reload trang |
| `pandas` | 2.2.3 | Xử lý và lọc dữ liệu |
| `requests` | 2.32.5 | Gọi REST API |
| `plotly` | 5.24.1 | Vẽ biểu đồ tương tác |
| `numpy` | 2.3.5 | Phép tính số học (dùng bởi pandas/plotly) |

Cài đặt đầy đủ:
```bash
pip install -r requirements.txt
```

---

## 8. Hướng Dẫn Deploy

### Cấu trúc file quan trọng

```
dhkg_dashboard/
├── app.py                   ← Entry point, chạy lệnh này
├── data_loader.py           ← Sửa API_BASE_URL nếu đổi môi trường
├── .streamlit/config.toml  ← Port và theme (mặc định port 8506)
├── styles/custom.css        ← CSS tùy chỉnh giao diện
├── requirements.txt         ← Dependencies
├── Dockerfile               ← Build Docker image
└── run_docker.sh            ← Script deploy Docker tự động
```

### Chạy local (venv)

```bash
python3.13 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py          # Truy cập http://localhost:8506
```

### Chạy production (Docker)

```bash
./run_docker.sh               # Build + start container, port 8506
```

### Lưu ý khi đổi môi trường

- **API endpoint**: Cập nhật hằng số `API_BASE_URL` trong `data_loader.py` dòng 35 nếu server API thay đổi.
- **Port**: Thay đổi giá trị `port` trong `.streamlit/config.toml` và tham số `-p` trong `run_docker.sh` / `Dockerfile` cùng lúc để tránh xung đột.
- Xem `how_to_run.md` để biết hướng dẫn chi tiết từng bước.
