# work-repo

AI・人間が再利用できる公開の開発支援ツールを開発・検証するリポジトリ。

## 方針
- 本リポジトリのツールの開発・テスト・公開に関連する処理のみを Actions で実行する。別プロジェクトの CI や無関係な計算の肩代わりには使わない。
- 公開情報のみ。秘密・個人情報・私有データ・契約制限データを投入しない。
- 標準 GitHub-hosted runner を使用。課金を伴う変更は禁止（所有者承認が必要）。
- 初期段階はコネクタによる実行・ログ取得の実証を優先する。

## 参照
- [GitHub Actions 利用条件](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features)
- [課金・再利用 Workflow](https://docs.github.com/en/actions/concepts/billing-and-usage)

## 現在利用できる機能

- 固定公開 fixture (example.com) の HTTP HEAD 診断ツール: [tools/http_probe.py](tools/http_probe.py)
- [Tool smoke test](.github/workflows/smoke.yml): GitHub コネクタからの起動・結果取得を実証済み。

### GitHub コネクタでの実行（所有者のみ）

1. 本リポジトリにタイトルが正確に `[work-repo] smoke` の Issue を作成する。本文は実行入力にならない。秘密や非公開情報を記載しない。
2. Actions の run 一覧（event=issues）で該当 run を特定する。実行名の `issue-<Issue番号>` で照合する。run ID と Artifact 名で結果を区別する。
3. run の jobs と job logs を取得し、HTTP 状態・成功/失敗を確認する。
4. 必要なら run の artifacts を列挙し、`smoke-<run_id>` ZIP をダウンロードし result.json を読む。保持期間は1日。
5. 証跡を確認後、検証 Issue を閉じる。別の要求は別 Issue とする。

手動 workflow_dispatch も定義済み（直接コネクタ操作は未提供、実行未検証）。main のツールや Workflow 変更の push でも自動実行される。任意 URL/コマンドの実行は未提供。

詳細と残課題: [Phase 0 検証記録](docs/phase-0.md)。


## Playwright ブラウザ検証（固定 fixture）

- [検証記録と制約](docs/browser-smoke.md)・[Workflow](.github/workflows/browser-smoke.yml)・[実行成功記録](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47214147854)
- main push による実行、Chromium でのクリック、PNG/JSON Artifact の取得、チャットでの画像の視覚確認を実証済み。
- 所有者用 Issue タイトルは `[work-repo] browser-smoke`（旧ローカル専用版で Issue #6 起動を実証済み。現行の公開プロフィール併用版は push で実証）。Artifact 名は `browser-smoke-<run_id>`。
- 任意 URL は対象外。現行版の固定公開プロフィールの検証は次節参照。

## 公開サイト診断（固定プロフィールの技術実証済み）

- [設計・制約・検証記録](docs/public-browser-probe.md)、[診断スクリプト](tools/public_browser_probe.cjs)。
- 現行 browser-smoke Workflow は固定ローカル fixture に加え、example.com と公開 Time-Ledger を対象とする開発支援ツール自体の検証を行う。Playwright 1.65.2 に更新。
- PC・スマホの PNG、メタデータ、横方向の表示崩れ等を確認する。任意URL・認証・フォーム送信は未提供。[push 実行](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47215358658) で4プロフィールの HTTP 200・PNG/JSON 生成・ダウンロード、Time-Ledger の PC/スマホ画像の視覚確認を実証済み。ネットワーク遮断は完全なセキュリティ境界ではない。
- 対象サイト固有の CI や定期監視は元リポジトリで行う。
