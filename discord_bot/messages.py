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


def fit_lines(lines, budget):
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


# 未実行ユーザー行の上限文字数。結果行 (fit_lines) とは別枠で、この行だけで本文を埋め尽くさないようにする
MAX_SKIPPED_LINE_LEN = 200


def _skipped_line(state):
    """中断時に未実行ユーザーの行を作る。中断していなければ None。

    長すぎる場合は入りきる人数まで名前を並べ、残りは「ほか N 名」で省略する。
    """
    aborted = (state.get("result") or {}).get("aborted") or {}
    skipped = aborted.get("skipped_users") or []
    if not skipped:
        return None
    prefix = "未実行: "
    shown = []
    for name in skipped:
        candidate = "、".join(shown + [name])
        if len(prefix) + len(candidate) > MAX_SKIPPED_LINE_LEN:
            break
        shown.append(name)
    names = "、".join(shown)
    if len(shown) < len(skipped):
        rest = f"ほか{len(skipped) - len(shown)}名"
        names = f"{names} {rest}" if names else rest
    return prefix + names


def build_completion_message(label, state):
    """スキャン完了メッセージを組み立てる。

    全ユーザーの取得に失敗した (new_battles が全員 None) 場合は、
    ✅ ではなく ⚠️ にして「完了したが取得できなかった」ことを伝える。
    認証切れ・1人目失敗で中断した場合は、中断理由と未実行ユーザーを示す。
    """
    users = result_users(state)
    aborted = (state.get("result") or {}).get("aborted") or {}
    if state.get("error_code") == "auth_expired":
        msg = ("🔒 認証セッション(Cookie)が切れているため、戦績を取得できませんでした。\n"
               "管理者に認証の更新(Cookie再取得)を依頼してください。")
        if aborted:
            msg = f"🔒 認証セッション(Cookie)が切れているため、{label}のスキャンを中断しました。\n" \
                  "管理者に認証の更新(Cookie再取得)を依頼してください。"
    elif aborted.get("reason") == "first_user_failed":
        skipped = aborted.get("skipped_users") or []
        msg = (f"⚠️ 1人目の取得に失敗したため、残り{len(skipped)}名のスキャンを中断しました。\n"
               "認証セッション(Cookie)切れ等の共通要因の可能性があります。")
    elif users and all(u.get("new_battles") is None for u in users):
        msg = f"⚠️ {label}のスキャンは完了しましたが、戦績を取得できませんでした。"
    else:
        msg = f"✅ {label}のスキャンが完了しました。"
    lines = format_result_lines(state)
    skipped_line = _skipped_line(state)
    if skipped_line:
        lines = lines + [skipped_line]
    if not lines:
        return msg
    body = "\n".join(lines)
    # 長い場合は途中で省略する
    if len(msg) + 1 + len(body) > MAX_MESSAGE_LEN:
        body = "\n".join(fit_lines(lines, MAX_MESSAGE_LEN - len(msg) - 1))
    return msg + "\n" + body
