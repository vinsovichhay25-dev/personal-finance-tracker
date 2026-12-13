import unittest

from app import app


class AppTests(unittest.TestCase):
    def test_home_route(self):
        response = app.test_client().get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_data(as_text=True), "Personal Finance Tracker is running!"
        )
