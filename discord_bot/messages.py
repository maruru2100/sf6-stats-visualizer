"""Discord bot のスキャン完了メッセージ組み立て (純粋関数のみ)。

bot.py 本体は discord / DB に依存するため、依存なしで単体テストできるよう分離している。
"""

# Discord の1メッセージ上限は 2000字。余裕を持ってこの長さに収める
MAX_MESSAGE_LEN = 1900


def result_users(state):
    """ジョブ結果のユーザーリストを取り出す。結果が無ければ空リスト"""
    result = state.get("result") or {}
    return result.get("users") or []


def format_result_lines(state):
    """ジョブ結果から、ユーザー別の新規保存件数の行を作る。結果が無ければ空リスト"""
    lines = []
    for u in result_users(state):
        name = u.get("player_name") or u.get("user_code") or "?"
        count = u.get("new_battles")
        if count is None:
            lines.append(f"・{name}: 取得できませんでした")
        else:
            lines.append(f"・{name}: {count}件")
    return lines


def _fit_lines(lines, budget):
    """行リストを budget 文字以内に収め、入りきらない分は「ほか N 名」で省略する。

    1行約15字のため上限に達するには120名超が必要で、巡回間の待ち時間と
    ポーリング上限 (14分) を考えると通常は到達しない。あくまで保険の処理。
    """
    kept = []
    total = 0
    for line in lines:
        if total + len(line) + 1 > budget:
            break
        kept.append(line)
        total += len(line) + 1
    if len(kept) < len(lines):
        kept.append(f"・ほか {len(lines) - len(kept)} 名（省略）")
    return kept


def build_completion_message(label, state):
    """スキャン完了メッセージを組み立てる。

    全ユーザーの取得に失敗した (new_battles が全員 None) 場合は、
    ✅ ではなく ⚠️ にして「完了したが取得できなかった」ことを伝える。
    """
    users = result_users(state)
    if users and all(u.get("new_battles") is None for u in users):
        msg = f"⚠️ {label}のスキャンは完了しましたが、戦績を取得できませんでした。"
    else:
        msg = f"✅ {label}のスキャンが完了しました。"
    lines = format_result_lines(state)
    if not lines:
        return msg
    body = "\n".join(lines)
    # 長い場合は途中で省略する
    if len(msg) + 1 + len(body) > MAX_MESSAGE_LEN:
        body = "\n".join(_fit_lines(lines, MAX_MESSAGE_LEN - len(msg) - 1))
    return msg + "\n" + body
