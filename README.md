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

現在は初期構築中。実証済みの手順のみ順次記載する。
