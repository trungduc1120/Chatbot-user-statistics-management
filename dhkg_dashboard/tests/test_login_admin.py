import sqlite3
import tempfile
import unittest
from pathlib import Path

import login


class LoginAdminTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "users.db"
        login.DB_PATH = self.db_path
        login.init_db()
        login.ensure_default_users()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_admin_authentication_and_user_management(self) -> None:
        admin = login.authenticate("admin", "admin123")
        self.assertIsNotNone(admin)
        self.assertEqual(admin["role"], "admin")

        sites = login.get_sites()
        self.assertTrue(any(site["name"] == "vnkgu" for site in sites))

        created = login.create_user("testuser", "pass123", "etugi")
        self.assertTrue(created)

        user = login.authenticate("testuser", "pass123")
        self.assertIsNotNone(user)
        self.assertEqual(user["school"], "etugi")

        login.update_user_password("testuser", "newpass")
        self.assertIsNotNone(login.authenticate("testuser", "newpass"))

        login.delete_user("testuser")
        self.assertIsNone(login.authenticate("testuser", "newpass"))

    def test_site_management(self) -> None:
        created = login.add_site("newsite")
        self.assertTrue(created)
        self.assertIn("newsite", [site["name"] for site in login.get_sites()])

        deleted = login.delete_site("newsite")
        self.assertTrue(deleted)
        self.assertNotIn("newsite", [site["name"] for site in login.get_sites()])

    def test_password_changes_are_preserved(self) -> None:
        self.assertTrue(login.update_user_password("etugi", "custom-pass"))
        login.ensure_default_users()
        self.assertIsNotNone(login.authenticate("etugi", "custom-pass"))
        self.assertIsNone(login.authenticate("etugi", "123456"))

    def test_legacy_schools_are_removed(self) -> None:
        self.assertTrue(login.add_site("school3"))
        self.assertTrue(login.add_site("school4"))
        self.assertTrue(login.add_site("customsite"))
        self.assertTrue(login.create_user("legacyuser", "pass123", "school3"))
        login.ensure_default_users()
        site_names = [site["name"] for site in login.get_sites()]
        self.assertNotIn("school3", site_names)
        self.assertNotIn("school4", site_names)
        self.assertIn("customsite", site_names)
        self.assertFalse(any(user["username"] == "legacyuser" for user in login.get_users()))

    def test_page_config_is_only_initialized_once(self) -> None:
        login.st.session_state.pop("_page_config_initialized", None)
        calls = []
        original_set_page_config = login.st.set_page_config

        def fake_set_page_config(**kwargs):
            calls.append(kwargs)

        login.st.set_page_config = fake_set_page_config
        try:
            login.configure_page("Title", "🔐", "wide")
            login.configure_page("Another", "📊", "centered")
        finally:
            login.st.set_page_config = original_set_page_config
            login.st.session_state.pop("_page_config_initialized", None)

        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["page_title"], "Title")

    def test_adding_site_creates_default_user_and_deleting_site_removes_site_users(self) -> None:
        self.assertTrue(login.add_site("newsite"))
        site_users = [user for user in login.get_users() if user["school"] == "newsite"]
        self.assertTrue(site_users)
        self.assertEqual(site_users[0]["username"], "newsite")
        self.assertEqual(site_users[0]["password"], "123456")

        self.assertTrue(login.create_user("manualuser", "pass123", "newsite"))
        self.assertTrue(login.delete_site("newsite"))
        self.assertFalse(any(user["school"] == "newsite" for user in login.get_users()))
        self.assertNotIn("newsite", [site["name"] for site in login.get_sites()])

    def test_init_db_migrates_legacy_port_column(self) -> None:
        conn = sqlite3.connect(self.db_path)
        conn.execute("DROP TABLE IF EXISTS users")
        conn.execute("DROP TABLE IF EXISTS users_old")
        conn.execute("DROP TABLE IF EXISTS sites")
        conn.execute("DROP TABLE IF EXISTS sites_old")
        conn.execute(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                school TEXT NOT NULL,
                port TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "INSERT INTO users (username, password, school, port) VALUES (?, ?, ?, ?)",
            ("legacy", "pass123", "vnkgu", "8080"),
        )
        conn.execute(
            """
            CREATE TABLE sites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                port TEXT NOT NULL
            )
            """
        )
        conn.execute("INSERT INTO sites (name, port) VALUES (?, ?)", ("legacy-site", "8080"))
        conn.commit()
        conn.close()

        login.init_db()
        login.ensure_default_users()
        self.assertIn("legacy-site", [site["name"] for site in login.get_sites()])
        self.assertTrue(login.create_user("migrated", "pass123", "legacy-site"))
        self.assertIsNotNone(login.authenticate("migrated", "pass123"))


if __name__ == "__main__":
    unittest.main()
