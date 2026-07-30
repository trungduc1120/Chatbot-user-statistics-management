import unittest

from data_loader import InteractionDataLoader


class SchoolLoaderTests(unittest.TestCase):
    def test_loader_uses_selected_school_in_url(self) -> None:
        loader = InteractionDataLoader(school="entugi")
        url = loader._build_api_url("2024-01-01", "2024-01-31", 1, 1000)
        self.assertIn("school=entugi", url)


if __name__ == "__main__":
    unittest.main()
