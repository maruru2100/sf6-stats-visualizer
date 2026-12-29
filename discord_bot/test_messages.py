"""discord_bot/messages.py の単体テスト (標準ライブラリ unittest のみ)。

リポジトリルートから:
    python discord_bot/test_messages.py

discord 等の依存を入れずに実行できる。
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from messages import MAX_MESSAGE_LEN, MAX_SKIPPED_LINE_LEN, fit_lines, build_completion_message  # noqa: E402


def _state(users):
    return {"result": {"users": users}}


def _user(name, count):
    return {"user_code": "code", "player_name": name, "new_battles": count}


class TestBuildCompletionMessage(unittest.TestCase):
    def test_all_failed_single_user_shows_warning(self):
        msg = build_completion_message("ユーザー `X`", _state([_user("X", None)]))
        self.assertEqual(
            msg,
            "⚠️ ユーザー `X`のスキャンは完了しましたが、戦績を取得できませんでした。\n"
            "・X: 取得できませんでした",
        )

    def test_all_failed_multiple_users_shows_warning(self):
        msg = build_completion_message("全ユーザー", _state([_user("A", None), _user("B", None)]))
        self.assertTrue(msg.startswith("⚠️ 全ユーザーのスキャンは完了しましたが"))
        self.assertIn("・A: 取得できませんでした", msg)
        self.assertIn("・B: 取得できませんでした", msg)

    def test_partial_failure_keeps_check_mark(self):
        msg = build_completion_message("全ユーザー", _state([_user("A", 3), _user("B", None)]))
        self.assertEqual(
            msg,
            "✅ 全ユーザーのスキャンが完了しました。\n・A: 3件\n・B: 取得できませんでした",
        )

    def test_all_success_keeps_check_mark(self):
        msg = build_completion_message("全ユーザー", _state([_user("A", 0), _user("B", 5)]))
        self.assertEqual(msg, "✅ 全ユーザーのスキャンが完了しました。\n・A: 0件\n・B: 5件")

    def test_zero_count_is_not_treated_as_failure(self):
        msg = build_completion_message("ユーザー `X`", _state([_user("X", 0)]))
        self.assertTrue(msg.startswith("✅"))

    def test_no_result_shows_header_only(self):
        for state in ({}, {"result": None}, {"result": {}}, _state([])):
            with self.subTest(state=state):
                self.assertEqual(
                    build_completion_message("全ユーザー", state),
                    "✅ 全ユーザーのスキャンが完了しました。",
                )

    def test_falls_back_to_user_code_when_name_missing(self):
        msg = build_completion_message(
            "全ユーザー", _state([{"user_code": "1234", "player_name": None, "new_battles": 2}])
        )
        self.assertIn("・1234: 2件", msg)

    def test_long_result_is_truncated_within_discord_limit(self):
        users = [_user(f"プレイヤー{i:03d}", i) for i in range(300)]
        msg = build_completion_message("全ユーザー", _state(users))
        # 省略行の分だけ MAX_MESSAGE_LEN を数文字超えうるが、Discord の上限 2000 字には収まる
        self.assertLess(len(msg), 2000)
        self.assertLessEqual(len(msg), MAX_MESSAGE_LEN + 30)
        lines = msg.split("\n")
        self.assertRegex(lines[-1], r"^・ほか \d+ 名（省略）$")
        omitted = int(lines[-1].split()[1])
        # ヘッダー1行 + 残した行 + 省略行
        self.assertEqual(len(lines) - 2 + omitted, 300)
        self.assertGreater(omitted, 0)


class TestAbortedMessage(unittest.TestCase):
    def test_auth_expired_without_abort_keeps_legacy_message(self):
        # 単体スキャン等、中断情報が無い認証切れは従来文面のまま
        state = {"error_code": "auth_expired", "result": None}
        msg = build_completion_message("ユーザー `X`", state)
        self.assertEqual(
            msg,
            "🔒 認証セッション(Cookie)が切れているため、戦績を取得できませんでした。\n"
            "管理者に認証の更新(Cookie再取得)を依頼してください。",
        )

    def test_auth_expired_abort_shows_completed_and_skipped(self):
        state = {
            "error_code": "auth_expired",
            "result": {
                "users": [_user("A", 3)],
                "aborted": {"reason": "auth_expired", "skipped_users": ["B", "C"]},
            },
        }
        msg = build_completion_message("全ユーザー", state)
        self.assertTrue(msg.startswith("🔒 認証セッション(Cookie)が切れているため、全ユーザーのスキャンを中断しました。"))
        self.assertIn("・A: 3件", msg)
        self.assertIn("未実行: B、C", msg)

    def test_first_user_failed_abort(self):
        state = {
            "error_code": "first_user_failed",
            "result": {
                "users": [_user("A", None)],
                "aborted": {"reason": "first_user_failed", "skipped_users": ["B", "C"]},
            },
        }
        msg = build_completion_message("全ユーザー", state)
        self.assertTrue(msg.startswith("⚠️ 1人目の取得に失敗したため、残り2名のスキャンを中断しました。"))
        self.assertIn("・A: 取得できませんでした", msg)
        self.assertIn("未実行: B、C", msg)

    def test_skipped_line_is_truncated_by_length(self):
        # 名前が長くても行全体が上限内に収まり、入りきらない分は「ほか N 名」になる
        skipped = [f"PLAYER_{i:02d}_" + "x" * 30 for i in range(20)]
        state = {
            "error_code": "first_user_failed",
            "result": {
                "users": [_user("A", None)],
                "aborted": {"reason": "first_user_failed", "skipped_users": skipped},
            },
        }
        msg = build_completion_message("全ユーザー", state)
        line = next(l for l in msg.split("\n") if l.startswith("未実行: "))
        self.assertLessEqual(len(line), MAX_SKIPPED_LINE_LEN + len(" ほか99名"))
        self.assertIn(skipped[0], line)
        self.assertNotIn(skipped[-1], line)
        shown = sum(1 for s in skipped if s in line)
        self.assertIn(f"ほか{len(skipped) - shown}名", line)

    def test_skipped_line_short_list_is_not_truncated(self):
        skipped = [f"U{i}" for i in range(12)]
        state = {
            "error_code": "first_user_failed",
            "result": {
                "users": [_user("A", None)],
                "aborted": {"reason": "first_user_failed", "skipped_users": skipped},
            },
        }
        msg = build_completion_message("全ユーザー", state)
        self.assertIn("未実行: " + "、".join(skipped), msg)
        self.assertNotIn("ほか", msg)


class TestFitLines(unittest.TestCase):
    def test_all_lines_fit_returns_unchanged(self):
        lines = ["aaaa", "bbbb"]
        # 各行 + 改行1文字ぶんでちょうど収まる
        self.assertEqual(fit_lines(lines, 10), lines)

    def test_exceeding_by_one_drops_last_line_and_adds_omitted(self):
        lines = ["aaaa", "bbbb"]
        self.assertEqual(fit_lines(lines, 9), ["aaaa", "・ほか 1 名（省略）"])

    def test_stops_at_first_line_that_does_not_fit(self):
        lines = ["aa", "bbbbbbbbbb", "cc"]
        self.assertEqual(fit_lines(lines, 6), ["aa", "・ほか 2 名（省略）"])


if __name__ == "__main__":
    unittest.main()
