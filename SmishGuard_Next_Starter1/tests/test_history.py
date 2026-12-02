import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from smishguard_next.history import Store, normalize_sender, normalize_timestamp


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "history.sqlite3"
        self.store = Store(self.path)

    def test_normalization_is_conservative(self):
        self.assertEqual(normalize_sender(" +1 (202) 555-0123 "), "+12025550123")
        self.assertNotEqual(normalize_sender("+12025550123"), normalize_sender("12025550123"))
        self.assertEqual(normalize_sender("Bank@EXAMPLE.COM"), "Bank@example.com")
        self.assertNotEqual(normalize_sender("BankCode"), normalize_sender("bankcode"))

    def test_timestamps_require_timezone_and_sort_as_utc(self):
        self.assertEqual(normalize_timestamp("2026-12-01T08:00:00-05:00"), "2026-12-01T13:00:00.000000+00:00")
        for value in ["yesterday", "2026-12-01T08:00:00", 123]:
            with self.assertRaises(ValueError):
                normalize_timestamp(value)

    def test_only_strictly_earlier_messages_are_context(self):
        self.store.add_message("Bank", "future", "2027-01-01T00:00:00Z")
        self.store.add_message("Bank", "second", "2026-12-02T00:00:00Z")
        self.store.add_message("Bank", "first", "2026-12-01T00:00:00Z")
        self.store.add_message("Other", "other", "2026-11-01T00:00:00Z")
        prior = self.store.history("Bank", before="2026-12-02T00:00:00Z")
        self.assertEqual([r["text"] for r in prior], ["first"])
        self.assertEqual([r["text"] for r in self.store.history("Bank", before="2026-12-03T00:00:00Z", limit=1)], ["second"])

    def test_history_does_not_create_relationship(self):
        for _ in range(5):
            self.store.add_message("Bank", "Promotion", "2026-01-01T00:00:00Z")
        self.assertEqual(self.store.get_relationship("Bank"), "unknown")
        self.store.set_relationship("Bank", "subscribed")
        self.assertEqual(self.store.get_relationship("Bank"), "subscribed")
        self.assertEqual(Store(self.path).get_relationship("Bank"), "subscribed")
        with self.assertRaises(ValueError):
            self.store.set_relationship("Bank", "trusted")

    def test_sql_parameters_and_analysis_persist(self):
        sender = "'; DROP TABLE messages; --"
        message_id = self.store.add_message(sender, "Quoted ' content")
        self.store.save_analysis(message_id, {"assessment": {"category": "unknown", "risk": "suspicious"}, "trace": []})
        row = self.store.list_messages()[0]
        self.assertEqual(row["sender"], sender)
        self.assertEqual(row["assessment"], "suspicious")
        self.assertEqual(row["analysis"]["assessment"]["risk"], "suspicious")
        self.assertEqual(self.store.counts(), {"messages": 1, "senders": 1})
        with self.assertRaises(ValueError):
            self.store.save_analysis(999, {})

    def test_concurrent_writes_and_delete(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda i: self.store.add_message("Bank", f"message {i}"), range(12)))
        self.assertEqual(self.store.counts()["messages"], 12)
        self.store.set_relationship("Bank", "recognized")
        self.store.delete_all()
        self.assertEqual(self.store.counts()["messages"], 0)
        self.assertEqual(self.store.get_relationship("Bank"), "unknown")

    def test_bounds(self):
        for sender, text in [("", "message"), ("Bank", ""), ("Bank", "a" * 20001)]:
            with self.assertRaises(ValueError):
                self.store.add_message(sender, text)
        with self.assertRaises(ValueError):
            self.store.history("Bank", limit=0)


if __name__ == "__main__":
    unittest.main()
