"""scraper/services.py の run_all_users 中断ロジックの単体テスト (unittest のみ)。

services は sqlalchemy / database / logger / scraper (Playwright) に依存するため、
import 前にスタブを差し込んで依存なしで実行できるようにしている。

リポジトリルートから:
    python scraper/test_services.py
"""

import sys
import types
import unittest
from collections import namedtuple
from pathlib import Path
from unittest import mock

# --- 依存モジュールのスタブ ---
sqlalchemy = types.ModuleType("sqlalchemy")
sqlalchemy.text = lambda q: q
sys.modules["sqlalchemy"] = sqlalchemy

database = types.ModuleType("database")
database.engine = None
sys.modules["database"] = database

logger = types.ModuleType("logger")
logger.write_log = lambda msg: None
sys.modules["logger"] = logger


class AuthExpiredError(Exception):
    pass


scraper = types.ModuleType("scraper")
scraper.AuthExpiredError = AuthExpiredError
scraper.scrape_sf6 = lambda *a, **k: 0
scraper.update_public_url = lambda f: None
sys.modules["scraper"] = scraper

sys.path.insert(0, str(Path(__file__).resolve().parent))
import services  # noqa: E402

User = namedtuple("User", ["user_code", "player_name"])


def _fake_engine(users):
    conn = mock.MagicMock()
    conn.execute.return_value.fetchall.return_value = users
    engine = mock.MagicMock()
    engine.connect.return_value.__enter__.return_value = conn
    return engine


class TestRunAllUsersAbort(unittest.TestCase):
    def setUp(self):
        services.job_state.update(
            running=False, job=None, started_at=None, finished_at=None,
            error=None, error_code=None, result=None,
        )
        self.users = [User("1", "A"), User("2", "B"), User("3", "C")]

    def _run(self, scrape_side_effect):
        with mock.patch.object(services, "engine", _fake_engine(self.users)), \
                mock.patch.object(services, "scrape_sf6", side_effect=scrape_side_effect) as m, \
                mock.patch.object(services.time, "sleep", lambda s: None):
            services.run_all_users()
        return m

    def test_first_user_failure_aborts_rest(self):
        m = self._run([None, 5, 5])
        self.assertEqual(m.call_count, 1)
        self.assertEqual(services.job_state["error_code"], "first_user_failed")
        aborted = services.job_state["result"]["aborted"]
        self.assertEqual(aborted["reason"], "first_user_failed")
        self.assertEqual(aborted["skipped_users"], ["B", "C"])
        self.assertEqual(
            services.job_state["result"]["users"],
            [{"user_code": "1", "player_name": "A", "new_battles": None}],
        )

    def test_second_user_failure_continues(self):
        m = self._run([3, None, 2])
        self.assertEqual(m.call_count, 3)
        self.assertIsNone(services.job_state["error_code"])
        self.assertNotIn("aborted", services.job_state["result"])

    def test_auth_expired_aborts_anywhere(self):
        m = self._run([3, AuthExpiredError("expired"), 2])
        self.assertEqual(m.call_count, 2)
        self.assertEqual(services.job_state["error_code"], "auth_expired")
        aborted = services.job_state["result"]["aborted"]
        self.assertEqual(aborted["reason"], "auth_expired")
        # 認証切れを検出した B は「取得失敗」として結果に残し、未実行は C のみ
        self.assertEqual(
            services.job_state["result"]["users"],
            [
                {"user_code": "1", "player_name": "A", "new_battles": 3},
                {"user_code": "2", "player_name": "B", "new_battles": None},
            ],
        )
        self.assertEqual(aborted["skipped_users"], ["C"])

    def test_auth_expired_on_first_user(self):
        m = self._run([AuthExpiredError("expired"), 5, 2])
        self.assertEqual(m.call_count, 1)
        self.assertEqual(services.job_state["error_code"], "auth_expired")
        self.assertEqual(
            services.job_state["result"]["users"],
            [{"user_code": "1", "player_name": "A", "new_battles": None}],
        )
        self.assertEqual(services.job_state["result"]["aborted"]["skipped_users"], ["B", "C"])

    def test_all_success(self):
        m = self._run([0, 5, 2])
        self.assertEqual(m.call_count, 3)
        self.assertIsNone(services.job_state["error_code"])
        self.assertNotIn("aborted", services.job_state["result"])


if __name__ == "__main__":
    unittest.main()
