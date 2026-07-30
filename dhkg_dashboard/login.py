import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from charts import IntentCharts
from data_loader import InteractionDataLoader
from data_processor import InteractionDataProcessor

DB_PATH = Path(__file__).parent / "users.db"


def connect_db() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def _table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    ).fetchone()
    return row is not None


def _get_columns(conn: sqlite3.Connection, table_name: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return {row[1] for row in rows}


def init_db() -> None:
    conn = connect_db()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            school TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL
        )
        """
    )

    if _table_exists(conn, "sites"):
        site_columns = _get_columns(conn, "sites")
        if "site_id" not in site_columns:
            cur.execute("ALTER TABLE sites RENAME TO sites_old")
            cur.execute(
                """
                CREATE TABLE sites (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    site_id TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL
                )
                """
            )
            cur.execute(
                """
                INSERT INTO sites (id, site_id, name)
                SELECT id, name AS site_id,
                       CASE WHEN lower(name) = 'vnkgu' THEN 'Đại học Kiên Giang' ELSE name END AS name
                FROM sites_old
                """
            )
            cur.execute("DROP TABLE sites_old")

    if _table_exists(conn, "users"):
        columns = _get_columns(conn, "users")
        if "role" not in columns or "port" in columns:
            cur.execute("ALTER TABLE users RENAME TO users_old")
            cur.execute(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    school TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user'
                )
                """
            )
            select_columns = ["id", "username", "password", "school"]
            if "role" in _get_columns(conn, "users_old"):
                select_columns.append("role")
            elif "port" in _get_columns(conn, "users_old"):
                select_columns.append("'user' AS role")
            else:
                select_columns.append("'user' AS role")
            cur.execute(
                f"INSERT INTO users (id, username, password, school, role) SELECT {', '.join(select_columns)} FROM users_old"
            )
            cur.execute("DROP TABLE users_old")

    conn.commit()
    conn.close()


def configure_page(title: str = "Login Dashboard", icon: str = "🔐", layout: str = "wide") -> None:
    if st.session_state.get("_page_config_initialized"):
        return
    st.set_page_config(page_title=title, page_icon=icon, layout=layout)
    st.session_state["_page_config_initialized"] = True


def ensure_default_users() -> None:
    conn = connect_db()
    cur = conn.cursor()
    init_db()

    default_sites = [
        ("vnkgu", "Đại học Kiên Giang"),
        ("etugi", "etugi"),
        ("lvc", "lvc"),
        ("vahcp", "vahcp"),
    ]

    legacy_sites = ["school3", "school4", "school5", "school6"]
    cur.execute(
        "DELETE FROM sites WHERE lower(site_id) IN ({})".format(
            ", ".join("?" for _ in legacy_sites)
        ),
        tuple(site.lower() for site in legacy_sites),
    )

    for site_id, name in default_sites:
        cur.execute(
            """
            INSERT OR IGNORE INTO sites (site_id, name) VALUES (?, ?)
            """,
            (site_id, name),
        )
        cur.execute(
            """
            UPDATE sites SET name = ? WHERE lower(site_id) = ?
            """,
            (name, site_id.lower()),
        )

    sample_users = [
        ("admin", "admin123", "vnkgu", "admin"),
        ("vnkgu", "123456", "vnkgu", "user"),
        ("etugi", "123456", "etugi", "user"),
        ("lvc", "123456", "lvc", "user"),
        ("vahcp", "123456", "vahcp", "user"),
    ]

    cur.execute(
        "DELETE FROM users WHERE lower(school) IN ({})".format(
            ", ".join("?" for _ in legacy_sites)
        ),
        tuple(site.lower() for site in legacy_sites),
    )

    for username, password, school, role in sample_users:
        cur.execute(
            """
            INSERT OR IGNORE INTO users (username, password, school, role)
            VALUES (?, ?, ?, ?)
            """,
            (username, password, school, role),
        )
        cur.execute(
            """
            UPDATE users
            SET school = ?, role = ?
            WHERE username = ?
            """,
            (school, role, username),
        )

    conn.commit()
    conn.close()


def authenticate(username: str, password: str) -> dict[str, Any] | None:
    conn = connect_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT username, school, role FROM users WHERE username=? AND password=?",
        (username, password),
    )
    row = cur.fetchone()
    conn.close()
    if row:
        return {"username": row[0], "school": row[1], "role": row[2]}
    return None


def get_sites() -> list[dict[str, Any]]:
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT site_id, name FROM sites ORDER BY site_id")
    rows = cur.fetchall()
    conn.close()
    return [{"site_id": row[0], "name": row[1]} for row in rows]


def get_site_display_name(site_id: str) -> str:
    if site_id == "Tất cả":
        return "Tất cả"
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sites WHERE lower(site_id) = lower(?)", (site_id,))
    row = cur.fetchone()
    conn.close()
    if row and row[0]:
        return row[0]
    return site_id


def get_users() -> list[dict[str, Any]]:
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT username, password, school, role FROM users ORDER BY username")
    rows = cur.fetchall()
    conn.close()
    return [
        {"username": row[0], "password": row[1], "school": row[2], "role": row[3]}
        for row in rows
    ]


def add_site(site_id: str, name: str = "") -> bool:
    cleaned_site_id = (site_id or "").strip()
    cleaned_name = (name or "").strip() or cleaned_site_id
    if not cleaned_site_id:
        return False
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM sites WHERE lower(site_id)=lower(?)", (cleaned_site_id,))
    if cur.fetchone():
        conn.close()
        return False
    cur.execute("INSERT INTO sites (site_id, name) VALUES (?, ?)", (cleaned_site_id, cleaned_name))
    cur.execute(
        "INSERT OR IGNORE INTO users (username, password, school, role) VALUES (?, ?, ?, 'user')",
        (cleaned_site_id, "123456", cleaned_site_id),
    )
    cur.execute(
        "UPDATE users SET school = ?, role = ? WHERE username = ?",
        (cleaned_site_id, "user", cleaned_site_id),
    )
    conn.commit()
    conn.close()
    return True


def delete_site(site_id: str) -> bool:
    cleaned_site_id = (site_id or "").strip()
    if not cleaned_site_id:
        return False
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE lower(school)=lower(?)", (cleaned_site_id,))
    cur.execute("DELETE FROM sites WHERE lower(site_id)=lower(?)", (cleaned_site_id,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def create_user(username: str, password: str, school: str) -> bool:
    cleaned_username = (username or "").strip()
    cleaned_password = (password or "").strip()
    cleaned_school = (school or "").strip()
    if not cleaned_username or not cleaned_password or not cleaned_school:
        return False

    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM sites WHERE lower(site_id)=lower(?)", (cleaned_school,))
    if not cur.fetchone():
        conn.close()
        return False

    cur.execute(
        "INSERT INTO users (username, password, school, role) VALUES (?, ?, ?, 'user')",
        (cleaned_username, cleaned_password, cleaned_school),
    )
    conn.commit()
    conn.close()
    return True


def update_user_password(username: str, new_password: str) -> bool:
    cleaned_username = (username or "").strip()
    cleaned_password = (new_password or "").strip()
    if not cleaned_username or not cleaned_password:
        return False
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("UPDATE users SET password=? WHERE username=?", (cleaned_password, cleaned_username))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def delete_user(username: str) -> bool:
    cleaned_username = (username or "").strip()
    if not cleaned_username:
        return False
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE username=?", (cleaned_username,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def login_page() -> dict[str, Any] | None:
    configure_page(title="Login Dashboard", icon="🔐", layout="centered")
    st.title("🔐 Đăng nhập Dashboard")
    st.caption("Tài khoản admin có thể xem toàn bộ site và quản lý user/site")

    with st.form("login_form"):
        username = st.text_input("Tên đăng nhập")
        password = st.text_input("Mật khẩu", type="password")
        submitted = st.form_submit_button("Đăng nhập")

        if submitted:
            if not username or not password:
                st.error("Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu")
                return None

            user = authenticate(username, password)
            if user:
                st.success(f"Đăng nhập thành công cho {user['role']}: {user['username']}")
                st.session_state["logged_in_user"] = user
                st.session_state["school"] = user["school"]
                st.rerun()
            else:
                st.error("Tên đăng nhập hoặc mật khẩu không đúng")
                return None

    return None


def _load_dataframe_for_site(school: str) -> pd.DataFrame:
    if school == "Tất cả":
        frames = []
        for site in get_sites():
            try:
                df = InteractionDataLoader(school=site["site_id"]).load_and_process()
            except Exception:
                df = pd.DataFrame(columns=["user_id", "question", "answer", "time_received", "time_answered", "respond_time", "platform", "intent"])
            if not df.empty:
                frames.append(df)
        if not frames:
            return pd.DataFrame(columns=["user_id", "question", "answer", "time_received", "time_answered", "respond_time", "platform", "intent"])
        return pd.concat(frames, ignore_index=True)

    try:
        return InteractionDataLoader(school=school).load_and_process()
    except Exception:
        return pd.DataFrame(columns=["user_id", "question", "answer", "time_received", "time_answered", "respond_time", "platform", "intent"])


def _render_dashboard(df: pd.DataFrame, school: str) -> None:
    processor = InteractionDataProcessor()
    charts = IntentCharts()
    display_name = get_site_display_name(school)

    if df.empty:
        st.warning(f"Không có dữ liệu trả về từ API cho site {display_name}.")
        return

    st.title(f"📊 Dashboard Thống kê người dùng Chatbot {display_name}")
    st.caption(f"Đang hiển thị dữ liệu cho {display_name}")

    stats = processor.compute_stats(df)
    intent_counts = processor.intent_distribution(df)
    platform_counts = processor.platform_distribution(df)
    monthly_df = processor.monthly_counts(df)
    rolling_df = processor.rolling_intent(df)
    hourly_df = processor.hourly_distribution(df)
    response_daily = processor.response_time_by_day(df)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Tổng số tin nhắn", f"{stats.total_records:,}")
    col2.metric("Số lượng user", f"{stats.unique_users:,}")
    col3.metric("Trung bình tin nhắn /ngày", f"{stats.avg_per_day:.1f} tin nhắn")
    col4.metric("Thời gian phản hồi (TB)", f"{stats.avg_response_seconds:.1f} s")

    st.subheader("🔎 Phân bố mục đích & nền tảng")
    chart_col1, chart_col2, chart_col3 = st.columns(3)
    with chart_col1:
        st.plotly_chart(charts.intent_distribution(intent_counts), use_container_width=True)
    with chart_col2:
        st.plotly_chart(charts.monthly_volume(monthly_df), use_container_width=True)
    with chart_col3:
        st.plotly_chart(charts.platform_distribution(platform_counts), use_container_width=True)

    st.subheader("📈 Xu hướng hàng ngày & phản hồi")
    trend_col1, trend_col2 = st.columns(2)
    with trend_col1:
        st.plotly_chart(charts.rolling_trend(rolling_df), use_container_width=True)
    with trend_col2:
        st.plotly_chart(charts.response_time_trend(response_daily), use_container_width=True)

    st.subheader("⏰ Phân bổ theo giờ trong ngày")
    st.plotly_chart(charts.hourly_distribution(hourly_df), use_container_width=True)


def _render_admin_management() -> None:
    st.markdown("### 🛠️ Quản trị hệ thống")
    sites = get_sites()
    users = get_users()

    admin_option = st.selectbox(
        "Chọn chức năng quản trị:",
        options=[
            "Quản lý Site",
            "Danh sách User",
            "Đổi mật khẩu User",
            "Thêm User mới",
            "Xóa User",
            "Thêm Site mới",
            "Xóa Site",
        ],
        key="admin_mgmt_option"
    )

    st.markdown("---")

    if admin_option == "Quản lý Site":
        st.markdown("**Danh sách Site trong hệ thống**")
        if sites:
            df_sites = pd.DataFrame(sites).rename(columns={"site_id": "site id", "name": "name"})
            st.dataframe(df_sites, use_container_width=True)
        else:
            st.info("Chưa có site nào.")

    elif admin_option == "Danh sách User":
        if users:
            passwords_revealed = st.session_state.get("passwords_revealed", False)
            col_title, col_btn = st.columns([2, 1])
            with col_title:
                st.markdown("**Danh sách User**")
            with col_btn:
                if not passwords_revealed:
                    if st.button("👁️ Xem", key="btn_show_pass_modal", use_container_width=True):
                        st.session_state["ask_admin_pass_modal"] = True
                else:
                    if st.button("🙈 Ẩn", key="btn_hide_pass", use_container_width=True):
                        st.session_state["passwords_revealed"] = False
                        st.rerun()

            if st.session_state.get("ask_admin_pass_modal", False) and not passwords_revealed:
                with st.form("verify_admin_pass_form"):
                    st.write("🔑 **Mật khẩu Admin:**")
                    admin_pass_input = st.text_input("Nhập pass admin", type="password", key="input_admin_verify_pass")
                    submit_verify = st.form_submit_button("Xác nhận", use_container_width=True)
                    if submit_verify:
                        current_user = st.session_state.get("logged_in_user", {})
                        conn = connect_db()
                        cur = conn.cursor()
                        cur.execute("SELECT password FROM users WHERE role='admin' AND username=?", (current_user.get("username", "admin"),))
                        admin_row = cur.fetchone()
                        conn.close()

                        real_admin_pass = admin_row[0] if admin_row else "admin123"
                        if admin_pass_input == real_admin_pass:
                            st.session_state["passwords_revealed"] = True
                            st.session_state["ask_admin_pass_modal"] = False
                            st.success("Xác thực thành công!")
                            st.rerun()
                        else:
                            st.error("Mật khẩu Admin không đúng!")

            display_users = []
            for u in users:
                display_users.append({
                    "username": u["username"],
                    "password": u["password"] if passwords_revealed else "••••••••",
                    "school": u["school"],
                    "role": u["role"]
                })
            st.dataframe(pd.DataFrame(display_users), use_container_width=True)
        else:
            st.info("Chưa có user nào.")

    elif admin_option == "Đổi mật khẩu User":
        with st.form("change_password_form"):
            target_user = st.text_input("Tên user cần đổi mật khẩu")
            new_password = st.text_input("Mật khẩu mới", type="password")
            submitted = st.form_submit_button("Đổi mật khẩu", use_container_width=True)
            if submitted:
                if update_user_password(target_user, new_password):
                    st.success("Đã đổi mật khẩu")
                    st.session_state["_admin_refresh_needed"] = True
                    st.rerun()
                else:
                    st.error("Không thể đổi mật khẩu")

    elif admin_option == "Thêm User mới":
        with st.form("add_user_form"):
            username = st.text_input("Tên đăng nhập mới")
            password = st.text_input("Mật khẩu", type="password")
            school = st.selectbox("Site ID", options=[site["site_id"] for site in sites], key="admin_add_user_site")
            submitted = st.form_submit_button("Thêm user", use_container_width=True)
            if submitted:
                if create_user(username, password, school):
                    st.success(f"Đã thêm user {username}")
                    st.rerun()
                else:
                    st.error("Không thể thêm user")

    elif admin_option == "Xóa User":
        with st.form("delete_user_form"):
            username = st.selectbox("Chọn user cần xóa", options=[user["username"] for user in users], key="admin_delete_user")
            submitted = st.form_submit_button("Xóa user", use_container_width=True)
            if submitted:
                if delete_user(username):
                    st.success("Đã xóa user")
                    st.rerun()
                else:
                    st.error("Không thể xóa user")

    elif admin_option == "Thêm Site mới":
        with st.form("add_site_form"):
            site_id = st.text_input("Site ID (vd: vnkgu)")
            site_name = st.text_input("Tên hiển thị (Name)")
            submitted = st.form_submit_button("Thêm site", use_container_width=True)
            if submitted:
                if add_site(site_id, site_name):
                    st.success("Đã thêm site")
                    st.session_state["_admin_refresh_needed"] = True
                    st.rerun()
                else:
                    st.error("Không thể thêm site")

    elif admin_option == "Xóa Site":
        with st.form("delete_site_form"):
            site_id = st.selectbox("Chọn site cần xóa", options=[site["site_id"] for site in sites], key="admin_delete_site")
            submitted = st.form_submit_button("Xóa site", use_container_width=True)
            if submitted:
                if delete_site(site_id):
                    st.success("Đã xóa site")
                    st.session_state["_admin_refresh_needed"] = True
                    st.rerun()
                else:
                    st.error("Không thể xóa site")


def logout() -> None:
    st.session_state.pop("logged_in_user", None)
    st.session_state.pop("school", None)
    st.session_state.pop("selected_school", None)
    st.session_state.pop("_page_config_initialized", None)
    st.session_state.pop("passwords_revealed", None)
    st.session_state.pop("ask_admin_pass_modal", None)


def render_self_password_form(username: str) -> None:
    with st.sidebar.expander("🔐 Đổi mật khẩu"):
        with st.form("self_change_password_form"):
            new_password = st.text_input("Mật khẩu mới", type="password", key=f"self_password_{username}")
            submitted = st.form_submit_button("Cập nhật mật khẩu", use_container_width=True)
            if submitted:
                if not new_password.strip():
                    st.error("Mật khẩu không được để trống")
                    return
                if update_user_password(username, new_password):
                    st.success("Đã cập nhật mật khẩu")
                    st.session_state["_admin_refresh_needed"] = True
                    st.rerun()
                else:
                    st.error("Không thể cập nhật mật khẩu")


def load_dashboard_for_user(user: dict[str, Any]) -> None:
    configure_page(title=f"Dashboard {user['school']}", icon="📊", layout="wide")

    if user.get("role") == "admin":
        st.sidebar.title("⚙️ Cấu hình")
        sites_list = get_sites()
        site_options = ["Tất cả"] + [site["site_id"] for site in sites_list]
        selected_site = st.sidebar.selectbox(
            "Chọn site muốn xem",
            options=site_options,
            format_func=lambda s: f"{get_site_display_name(s)} ({s})" if s != "Tất cả" else "Tất cả",
            key="selected_admin_site"
        )
        st.session_state["selected_school"] = selected_site
        st.sidebar.caption("Admin có thể xem toàn bộ site và quản lý user/site")
    else:
        selected_site = user["school"]
        st.session_state["selected_school"] = selected_site
        st.sidebar.title("📊 Menu")

    st.sidebar.markdown("---")
    st.sidebar.subheader("👤 Tài khoản")
    st.sidebar.write(f"**Người dùng:** `{user['username']}`")
    st.sidebar.write(f"**Vai trò:** `{user['role']}`")
    
    render_self_password_form(user["username"])

    if user.get("role") == "admin":
        with st.sidebar.expander("🛠️ Quản trị hệ thống"):
            _render_admin_management()
    
    st.sidebar.markdown(" ")
    if st.sidebar.button("🚪 Đăng xuất", use_container_width=True):
        logout()
        st.rerun()

    df = _load_dataframe_for_site(selected_site)
    _render_dashboard(df, selected_site)


def main() -> None:
    configure_page()
    init_db()
    ensure_default_users()

    if "logged_in_user" not in st.session_state:
        login_page()
        return

    user = st.session_state["logged_in_user"]
    load_dashboard_for_user(user)


if __name__ == "__main__":
    main()
