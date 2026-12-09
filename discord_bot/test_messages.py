"""discord_bot/messages.py の単体テスト (標準ライブラリ unittest のみ)。

リポジトリルートから:
    python discord_bot/test_messages.py

discord 等の依存を入れずに実行できる。
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from messages import MAX_MESSAGE_LEN, _fit_lines, build_completion_message  # noqa: E402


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


class TestFitLines(unittest.TestCase):
    def test_all_lines_fit_returns_unchanged(self):
        lines = ["aaaa", "bbbb"]
        # 各行 + 改行1文字ぶんでちょうど収まる
        self.assertEqual(_fit_lines(lines, 10), lines)

    def test_exceeding_by_one_drops_last_line_and_adds_omitted(self):
        lines = ["aaaa", "bbbb"]
        self.assertEqual(_fit_lines(lines, 9), ["aaaa", "・ほか 1 名（省略）"])

    def test_stops_at_first_line_that_does_not_fit(self):
        lines = ["aa", "bbbbbbbbbb", "cc"]
        self.assertEqual(_fit_lines(lines, 6), ["aa", "・ほか 2 名（省略）"])


if __name__ == "__main__":
    unittest.main()
