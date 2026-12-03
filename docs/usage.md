# 新規チャット用：共通開発支援基盤の利用ガイド

## まず選択する
- 対象プロジェクトで実行できる作業はその環境・CIを優先。実行環境の制約を確認し、必要な場合のみ本リポジトリの既存ツールを参照。
- README.md、AGENTS.md、該当検証記録を読む。利用可能なプラグイン・Skillsを確認し、有効な場合に使用する。
- 本リポジトリの Actions は共通ツール自体の開発・検証のみ。別プロジェクトの CI や監視を肩代わりしない。既存の診断コードは、必要に応じ元プロジェクトに移植・SHA固定で参照する。
- 実行に秘密、私有情報、契約制限データを使用しない。任意コマンド・任意URLサービス化は禁止。

## 機能選択
| 目的 | ツール/操作 | 参照 |
|---|---|---|
| HTTP接続・DNS/TCP/TLS/HTTPの切り分け | smoke | network-probe.md / phase-0.md |
| 画面取得・ブラウザ操作の確認 | browser-smoke / browser-probe example | browser-profile-routing.md |
| 公開ページの画面取得実証 | browser-probe time-ledger（限定実証） | public-browser-probe.md |
| SEO/性能/アクセシビリティ診断実証 | lighthouse-smoke | lighthouse-smoke.md |
| Lighthouse JSONの圧縮 | ローカル node tools/lighthouse_summary.cjs report.json | lighthouse-smoke.md |
| Artifactの検収 | ローカル python3 tools/artifact_verify.py artifact.zip --manifest expected.json | artifact-verify.md |
| CLIと音声処理の互換性確認 | cli-smoke（実証状況を確認） | cli-smoke.md |

## GitHub コネクタの操作
1. owner/repo を kettle1771104-cmyk/work-repo に固定し、READMEのコマンドを確認する。既存の実行結果があれば、不要な再実行を避ける。
2. 必要な開発検証だけ、新規 Issue のタイトルを [work-repo] <操作> に完全一致させる。本文には秘密や実行命令を記載しない。
3. Actions run一覧で workflow名と issue番号を照合。run IDを記録する。skipped / queued / in_progress / completed を区別する。
4. jobs・logsを取得し、目的のstepの実行結果と終了状態を確認。Workflowのsuccessだけでは拒否された要求と区別できないことがある。
5. artifact一覧から対応する名前とIDを確認し、必要な場合のみダウンロード。[Artifact検収手順](artifact-verify.md)で一覧・ハッシュと独立manifestを照合し、ZIP内は既知のエントリだけ読み、画像の生成と視覚確認を区別する。通常保持期間は1日。
6. 結果確認後に自分で作った検証Issueを閉じる。必要な証跡はdocsに記録。未完了なら状況をそのまま記録し、推測で成功にしない。

## 新規チャットへの短い指示
「work-repo の README.md と AGENTS.md、docs/usage.md を読み、該当する既存の開発支援ツールがあれば再利用してください。元プロジェクトのCIは元プロジェクトで行い、利用条件と秘密情報の境界を守ってください。実行証跡を確認し、使ったプラグイン・Skillsを報告してください。」

## 未解決
別の新規チャットによる独立した手順の再現、第三者IDの実地拒否、独立セキュリティレビュー、各プロジェクトの正式導入は未完了。作業者が次に必要とする機能を優先し、不必要な機能追加を行わない。
