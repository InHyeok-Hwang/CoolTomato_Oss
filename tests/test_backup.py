import copy
import json
import sqlite3
import unittest
from decimal import Decimal
from unittest.mock import patch

import backup
import db
import trading
from market import Quote, DEMO, FIRST_DAY, now


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executescript(db.SCHEMA)
        trading.setup(self.conn, "student", "", FIRST_DAY)
        self.ident = str(trading.account(self.conn)["id"])
        self.quote = Quote("AAPL", Decimal(100000), DEMO, FIRST_DAY, now())
        trading.execute(self.conn, self.quote, "buy", "3", self.ident, "a" * 32, FIRST_DAY)
        trading.execute(self.conn, self.quote, "sell", "1", self.ident, "b" * 32, FIRST_DAY)

    def data(self):
        return backup.decode(backup.export_account(self.conn))

    def test_roundtrip_new_account_and_continue_trade(self):
        data = self.data()
        backup.restore_account(self.conn, data, self.ident)
        ident = str(trading.account(self.conn)["id"])
        self.assertNotEqual(ident, self.ident)
        result = self.data()
        self.assertEqual(result["account"], data["account"])
        self.assertEqual(result["positions"], data["positions"])
        self.assertEqual(result["checkpoints"], data["checkpoints"])
        self.assertEqual(len(result["trades"]), 2)
        with self.assertRaises(trading.TradeError):
            trading.execute(self.conn, self.quote, "sell", "1", self.ident, "c" * 32, FIRST_DAY)
        trading.execute(self.conn, self.quote, "sell", "2", ident, "d" * 32, FIRST_DAY)
        self.assertEqual(trading.account(self.conn)["cash"], 1000000)

    def test_empty_browser_restore_and_finished_state(self):
        data = self.data()
        data["account"]["finished"] = 1
        other = db.connect(":memory:")
        self.addCleanup(other.close)
        other.executescript(db.SCHEMA)
        backup.restore_account(other, data, "")
        self.assertEqual(backup.decode(backup.export_account(other))["positions"], data["positions"])
        self.assertEqual(trading.account(other)["finished"], 1)
        with self.assertRaises(trading.TradeError):
            trading.active_account(other, str(trading.account(other)["id"]), FIRST_DAY)

    def test_invalid_uploads_preserve_account(self):
        original = backup.export_account(self.conn)
        mutations = [
            lambda d: d.update(version=2),
            lambda d: d["account"].update(cash=-1),
            lambda d: d["account"].update(cash=True),
            lambda d: d["account"].update(current_day="2024-02-31"),
            lambda d: d["account"].update(cash=999999),
            lambda d: d["positions"][0].update(symbol="../../other"),
            lambda d: d["positions"][0].update(units=999),
            lambda d: d["trades"][0].update(unit_price="NaN"),
            lambda d: d["trades"][0].update(amount=1),
            lambda d: d["trades"][1].update(request_id="a" * 32),
            lambda d: d["trades"][0].update(source="fake"),
            lambda d: d["checkpoints"].append(d["checkpoints"][0]),
            lambda d: (d["account"].update(current_day="2024-01-02"),
                       d["checkpoints"][0].update(total=0),
                       d["checkpoints"].append({"day": "2024-01-02", "total": 1000000})),
            lambda d: d.update(sql="DROP TABLE account"),
        ]
        for mutate in mutations:
            data = json.loads(original)
            mutate(data)
            with self.subTest(data=data):
                with self.assertRaises(backup.BackupError):
                    backup.decode(json.dumps(data).encode())
                self.assertEqual(backup.export_account(self.conn), original)
        for raw in (b"", b"[]", b"{", b"\xff", b'{"version":1,"version":1}',
                    b"[" * 2000, b"x" * (backup.MAX_BYTES + 1)):
            with self.assertRaises(backup.BackupError):
                backup.decode(raw)
            self.assertEqual(backup.export_account(self.conn), original)

    def test_stale_restore_form_and_database_failure_roll_back(self):
        data = self.data()
        original = backup.export_account(self.conn)
        with self.assertRaises(backup.BackupError):
            backup.restore_account(self.conn, data, "wrong")
        self.assertEqual(backup.export_account(self.conn), original)
        self.conn.execute("""CREATE TRIGGER fail_restore BEFORE INSERT ON trades
                             BEGIN SELECT RAISE(ABORT, 'test'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            backup.restore_account(self.conn, data, self.ident)
        self.assertEqual(backup.export_account(self.conn), original)

    def test_empty_and_oversized_export(self):
        with patch("backup.MAX_BYTES", 10):
            with self.assertRaises(backup.BackupError):
                backup.export_account(self.conn)
        trading.reset(self.conn, self.ident)
        with self.assertRaises(backup.BackupError):
            backup.export_account(self.conn)
