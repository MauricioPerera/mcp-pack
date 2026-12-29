"""JSON booleans cannot stand in for numeric protocol IDs."""
import unittest

from test_mcp_results import exchange, TEXT


class ResponseIds(unittest.TestCase):
    def test_wrong_id_stops_before_listing_tools(self):
        for wrong in (True, False, None, "1", 2, [], {}):
            calls = []
            with self.subTest(wrong=wrong):
                with self.assertRaises(ValueError):
                    exchange({"content": [TEXT]}, hello_id=wrong, calls=calls)
                self.assertEqual([call["method"] for call in calls], ["initialize"])

    def test_ping_ids_must_be_strings_or_numbers(self):
        for wrong in (True, False, None, [], {}):
            messages = [{"method": "ping", "id": wrong}]
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                exchange({"content": [TEXT]}, messages=messages)

    def test_real_numbers_strings_and_notifications_still_work(self):
        for value in (1, 1.0):
            calls = []
            messages = [{"method": "notifications/progress"}, {"method": "ping", "id": "abc"},
                        {"method": "ping", "id": 0}]
            exchange({"content": [TEXT]}, hello_id=value, messages=messages, calls=calls)
            self.assertEqual([v["id"] for v in calls if "result" in v], ["abc", 0])
            self.assertEqual([v["method"] for v in calls if "method" in v][-3:],
                             ["tools/list", "tools/call", "tools/call"])
