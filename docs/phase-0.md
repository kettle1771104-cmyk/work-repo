# Phase 0 検証記録 — 2026-12-04 JST

## コネクタと実行結果

初期状態は空の public リポジトリ。GitHub コネクタの contents 書き込みで main と Workflow を作成できた。新規 workflow_dispatch を直接呼ぶ操作は現在のコネクタ一覧にはない。既存 run の再実行操作はあるが未検証。Workflow の個別取得、run 一覧、jobs、logs、artifacts の取得は成功した。

| 実行要求 | run | 結果 |
| --- | --- | --- |
| Workflow 作成の push | [47212714284](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47212714284) | success, HTTP 200 |
| Issue [#1](https://github.com/kettle1771104-cmyk/work-repo/issues/1) | [47212739331](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47212739331) | success, HTTP 200 |
| 並行 Issue #2/#3 の一方 | [47212852277](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47212852277) | success |
| 並行 Issue #2/#3 の他方 | [47212870324](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47212870324) | success |

並行の二つの run の実行期間は 07:01:04–07:01:14 と 07:01:09–07:01:17 JST。時間が重複し、各ジョブは成功し別名の Artifact が生成された。固定テストで衝突しないことを確認したが、将来の可変タスクや重複要求の排除までは未検証。

Issue #1 のジョブログ 144634138901 から HTTP 200 と URL・Content-Type を確認。Artifact 15777117574 をコネクタで ZIP としてダウンロードし、同じチャットの実行環境で result.json を実際に展開・読取。ログと一致した。画像・ブラウザ・大容量バイナリの読取は未検証。

## セキュリティと利用条件

所有者の数値 ID で Issue 発行者と送信者を照合し、タイトルが完全一致した場合だけ固定テストを実行。Issue 本文は処理しない。標準 Ubuntu runner、contents: read、5 分上限、1 日 Artifact 保持、依存 Action の SHA 固定、checkout の認証情報永続化無効。第三者による実際の発行テストは未実施。公開ログ・成果物に秘密情報を入れない。権限のある共同作業者による main や手動実行は別の信頼境界。

- [Actions 固有の利用条件](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features)：関連ソフトウェアの開発・試験・公開に無関係な処理には GitHub-hosted runner を利用しない。
- [課金と再利用](https://docs.github.com/en/actions/concepts/billing-and-usage)：公開の標準 runner は無料。再利用 Workflow の課金は呼び出し元に帰属。
- [イベント仕様](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)：Issue イベントはデフォルトブランチの Workflow が必要。
実際の請求額・利用枠は管理画面未確認。任意 URL、任意コマンド、プロジェクト固有処理を実行する機構は提供しない。

## 次の作業

1. 固定画像 fixture を Artifact 化し、同一チャットで視覚読取できるか実証。
2. Playwright の再利用可能な診断ツールを開発し、管理された公開 fixture で検証。入力の制限、ログの秘匿、ブラウザ依存の固定を設計。
3. 実プロジェクトの制約と比較し、規約上許容される範囲でツール自体の機能試験を行う。各プロジェクト固有の CI は元リポジトリで実行。
4. 需要に応じて HTTPS 診断、SEO、CLI/OSS 互換性検証を追加。過剰な実行基盤を構築しない。

Phase 0 のテキスト実行ループは成立。初期構築全体は未完（実プロジェクトの制約解消・画像・第三者拒否試験等が残る）。

## 追加検証：要求と結果の対応・不正形式拒否

- Workflow の run-name にイベント、Issue 番号、run_number を追加。変更 push [47213136663](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47213136663) 成功。
- Issue #4 → [47213165739](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47213165739) は実行名に issue-4 を含み成功。
- 許可されないタイトルの Issue #5 → [47213175411](https://github.com/kettle1771104-cmyk/work-repo/actions/runs/47213175411) は skipped。第三者 ID による実地試験とは区別する。
