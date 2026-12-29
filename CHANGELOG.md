# 変更履歴 (CHANGELOG)

このプロジェクトの主な変更を記録します。
形式は [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に準拠し、
バージョニングは [セマンティック バージョニング](https://semver.org/lang/ja/) を使います。

- 変更はまず `Unreleased` に追記し、リリース時にバージョン節へ移します（手順は [docs/release.md](docs/release.md)）。
- 移行ツール (tools/migration) のバックアップ形式の版 (`format_version`) は、このバージョンとは別の独立した番号です。

## [Unreleased]

### Added
- 移行ツールにマージ（差分挿入）機能 `merge.py` を追加。別システムのバックアップ zip から、既存データを優先して無い分だけを取り込める（Issue #44）
- Discord bot の `/scan_all` / `/scan_user` の完了報告に、ユーザー別の新規保存件数を表示するようにした (Issue #46)。あわせてスクレイパー API の `GET /scrape/status` のジョブ状態に `result`（ユーザー別の新規保存件数）を追加

### Changed
- `GET /scrape/status` の Swagger 説明に `result`（ユーザー別の新規保存件数、`new_battles` が null のユーザーは取得失敗、巡回中は処理済み分まで逐次反映、結果なし・開始前失敗時は null）の記載を追加 (Issue #50)
- Discord bot の完了報告の省略ロジック (2000字制限対策) を `fit_lines` に切り出して整理。表示内容・省略の境界は従来と同一 (Issue #49)

### Fixed
- 全ユーザースキャンで、1人目の取得に失敗したら残りを中断し、理由と未実行ユーザーを Discord メッセージで知らせるようにした。あわせて、認証切れでプロフィールページが描画できていない場合を「新規0件」ではなく取得失敗として判定するようにした (Issue #56)
- 全ユーザー巡回でアクティブユーザーが0件の場合も、ジョブ状態の `result` に `{"users": []}` が入るようにした。「対象0名」と「結果なし」を区別できるようにするため (Issue #51)
- Discord bot のスキャン完了報告で、全ユーザーの戦績取得に失敗した場合は ✅ ではなく ⚠️ で「取得できませんでした」と表示するようにした (Issue #48)
- 定期巡回の実行状態が `GET /scrape/status` の `job` / `started_at` / `finished_at` / `error` / `result` に反映されず、前回の手動ジョブの値が残っていたのを修正。定期巡回も手動実行と同じジョブ状態の初期化・記録を通るようにした (Issue #46)
- 全ユーザー巡回中に想定外のエラーで中断した場合、ログだけでジョブのエラーとして記録されず正常終了扱いになっていたのを修正 (Issue #46)

## [0.1.0] - 2026-11-26

初回リリースとして、現行 main の状態に付けるベースライン。
（タグ `v0.1.0` は本変更のマージ後に付与する）

### Added
- Buckler's Booty のスクレイピング (Playwright): 戦績と PlayStats の自動取得、自動追従スキャン、強制スキャンモード、ページネーション不具合の修正
- 認証まわり: Cookie 期限切れの検知と通知、Chrome を使った認証 Cookie の更新 (auth_refresh)
- データ基盤: PostgreSQL + Flyway によるスキーマ管理 (V1〜V8)、分析用ビュー `v_battle_analytics`（名前変更対応の user_id 連携を含む）
- REST API: scraper に FastAPI を追加し、管理画面 (Streamlit) を API クライアントとして分離。Swagger の日本語説明と Authorize 対応
- Metabase 連携: 分析ダッシュボードと SQL 資産 (analytics/queries)、cloudflared トンネルによる外部公開、公開モードの `.env` 設定による自動判定 (#35)
- Discord Bot: `/scan_user` / `/scan_all` によるスキャン操作、`/info` コマンド、`/url` / `/update_url`、`/request` による匿名の要望 (意見箱) 送信と `/show_requests` による一覧確認
- 管理画面: ターゲットユーザーの管理 (有効/無効、メモ)、実行ログとスクリーンショットの確認、要望管理
- 移行・バックアップツール (tools/migration): DB と Metabase データのバックアップ / リストア / PC 間移行 (#34)
- CI: GitHub Actions による軽量 CI (移行ツールの単体テスト、Python 構文チェック、docker compose 設定の検証。Ubuntu / Windows × Python 3.10 / 3.12) と README の CI バッジ (#36)
- 依存管理: Python 依存 (requirements.txt) のバージョン固定と `.python-version` の追加。脆弱性修正は Dependabot security updates で受ける方針 (#38)
- ドキュメント: GitHub Pages (セットアップ / 運用 / 分析SQL / 移行 / リリース手順)、変更履歴 (CHANGELOG.md)

[Unreleased]: https://github.com/maruru2100/sf6-stats-visualizer/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/maruru2100/sf6-stats-visualizer/releases/tag/v0.1.0

