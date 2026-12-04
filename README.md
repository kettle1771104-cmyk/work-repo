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
- [通信経路の段階別診断](docs/network-probe.md)：DNS・TCP・TLS・HTTPを区別し、固定fixtureのGET結果を network-result.json に記録。従来のHEAD結果も維持。
- [Tool smoke test](.github/workflows/smoke.yml): GitHub コネクタからの起動・結果取得を実証済み。

### GitHub コネクタでの実行（所有者のみ）

1. 本リポジトリにタイトルが正確に `[work-repo] smoke` の Issue を作成する。本文は実行入力にならない。秘密や非公開情報を記載しない。
2. Actions の run 一覧（event=issues）で該当 run を特定する。実行名の `issue-<Issue番号>` で照合する。run ID と Artifact 名で結果を区別する。
3. run の jobs と job logs を取得し、HTTP 状態・成功/失敗を確認する。
4. 必要なら run の artifacts を列挙し、`smoke-<run_id>` ZIP をダウンロードし result.json を読む。保持期間は1日。
5. 証跡を確認後、検証 Issue を閉じる。別の要求は別 Issue とする。

手動 workflow_dispatch も定義済み（直接コネクタ操作は未提供、実行未検証）。main のツールや Workflow 変更の push でも自動実行される。任意 URL/コマンドの実行は未提供。

詳細と残課題: [Phase 0 検証記録](docs/phase-0.md)。


## ブラウザ診断（登録済みプロフィール）

所有者の新規 Issue タイトルを次のいずれかに完全一致させる。本文は実行入力として使用しない。

| Issue タイトル | 対象 |
| --- | --- |
| `[work-repo] browser-smoke` | ローカルの操作・画像 fixture のみ |
| `[work-repo] browser-probe example` | example.com の PC・スマホ診断 |
| `[work-repo] browser-probe time-ledger` | 公開 Time-Ledger の PC・スマホ診断（ツール自体の限定的な開発検証のみ） |

- 実行名の `issue-<番号>` で run を特定し、job logs と `browser-smoke-<run_id>` Artifact を取得。1日保持。
- main の対象ファイル変更 push はローカルと example のみを回帰検証する。手動 dispatch はローカルのみ。
- 所有者 ID・イベント・正確なタイトルをブラウザ導入前に再検証。任意 URL、コマンド、認証、フォーム送信は禁止。
- 同一オリジン GET/HEAD のみに制限するが、OS レベルのネットワーク隔離ではない。対象サイトの通常ブラウザ表示と異なりうる。
- [従来のブラウザ実証](docs/browser-smoke.md)・[公開サイト実証](docs/public-browser-probe.md)・[今回の選択方式と検証状況](docs/browser-profile-routing.md)
- 本ツールを個別プロジェクトで継続的に使う場合はコードを元リポジトリの CI で使用する。work-repo で他プロジェクトの CI や監視を代替しない。

## Lighthouse 診断（固定 fixture 実証済み）

- [固定ローカル fixture の検証記録](docs/lighthouse-smoke.md)・[Workflow](.github/workflows/lighthouse-smoke.yml)。性能・アクセシビリティ・SEO・ベストプラクティスの4分類を測定し、JSON/HTML レポートを生成する。
- 所有者の Issue タイトル `[work-repo] lighthouse-smoke`、関連ファイル変更の main push または main の手動 dispatch。任意URLは受け付けない。実行成功は検証記録を参照。

### AI向けレポート要約

`node tools/lighthouse_summary.cjs report.json > compact.json`（Node.js、追加依存なし、ローカルで実行）。既存のLighthouse JSONから、カテゴリ点数、改善項目ID、計測値と単位、監査エラー、未評価数を抽出する。ネットワーク接続やブラウザ起動は不要。元レポートを保持し、必要な監査詳細は元レポートから確認する。

固定fixtureの実測: 316,613 → 1,424 bytes（99.55%削減、トークン数の実測ではない）。[検証記録](docs/lighthouse-smoke.md)。入力は信頼できるLighthouseレポートに限定し、要約を秘密除去・匿名化の保証とみなさない。

## CLI・OSS互換性（一部実証済み）

- [CLI検証](docs/cli-smoke.md)：Python・Node.js・Git・curl・jq・FFmpeg・ffprobeのバージョンと固定fixtureの実行結果を確認する。所有者用Issueタイトルは `[work-repo] cli-smoke`。任意コマンドは受け付けない。

## 別チャットからの利用

[軽量カタログ](docs/tool-catalog.md) と [単一Skillの索引同期](docs/skill-index-sync.md) を参照。実行時は [共通基盤利用ガイド](docs/usage.md) を参照。既存ツールの選択、コネクタ操作、実行結果の確認、元プロジェクトへの移植方針を記載。

## Artifact検収

[検収ツールと手順](docs/artifact-verify.md)。ZIPの読み取り専用一覧・SHA-256照合。独立した期待manifestを使う。所有者Issue `[work-repo] artifact-smoke` は固定合成fixtureの開発検証のみ。実地検証の状態は記録参照。

## Sitemapのローカル検査（固定fixture実証済み）

[検査手順](docs/sitemap-check.md)。取得済みXML/テキストとrobots宣言をオフラインで検査。実際の索引状態・クロール許可は対象外。

## 静的資産のローカル検収

[利用手順](docs/asset-check.md)。HTML直接参照と明示指定モデルmanifestの重みファイルを検査。HTTP配信・実行時依存は対象外。

## CLI権限の合成fixture診断

[利用手順](docs/permission-probe.md)。許可・拒否・未確認を対照実験と区別するローカル診断。Windows/ベンダーCLIの実際の権限は未検証。設定変更は行わない。

## Windowsタスクスケジューラの読み取り専用診断

[利用手順](docs/task-check.md)。登録内容の一致、実行状態、指定時刻範囲の開始、終了コードを分離。実タスクの作成・変更・起動は行わない。合成モックで検証、実機は未確認。

## 中断復旧・保存入力の検収

[中断復旧fixture](docs/resume-fixture.md)・[CSV/JSON入力契約](docs/input-check.md)。合成ジョブと保存済みデータの検査であり、本番自動再開やデータ取得・計算の代替ではない。[#13の利用先検証・引継ぎ](docs/issue-13-handoff.md)を参照。

## Windows Claude Code CLI の起動前診断

[未検出・Desktop競合・バイナリ起動・認証の切り分け](docs/windows-claude-cli.md)。手順のみ、実環境の導入事例に基づく。自動インストール・認証変更・公開CIでのレビューは行わない。
