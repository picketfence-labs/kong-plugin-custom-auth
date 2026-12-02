# Custom認証プラグインのストリーム配信デモ

`docs/design-brief.md`、`docs/INSTRUCTIONS.md`、`docs/TESTING.md`の順に読む。
適用標準は`demo-repo/v0.1`。設計書の役割・実ファイル・唯一の管理ツールを実物と一致させ、
同じ資源を複数のツールから変更しない。

- Luaの編集正本は`plugins/<name>/kong/plugins/<name>/`。
  `python3 scripts/demo.py render`は`deck/2-with-auth-plugin.yaml`内の
  `custom_plugins`生成領域だけを更新する。Service・Route・プラグインインスタンスは
  同じYAMLで直接編集し、生成されたLuaは手編集しない。
- Terraformは`infra/terraform/`で既存Konnect CPだけを管理する。既存CPをインポートし、
  作り直さない。decKは配信定義とすべてのGatewayエンティティを管理する。
- `python3 scripts/demo.py deck validate`と`diff`を`sync`より先に行う。
  オンライン操作前に対象CP、作成・更新・削除、秘密値の扱いを確認する。
- ローカル検証はComposeプロジェクト`kong-custom-auth-streaming`だけを対象とする。
  他のGateway・コンテナを変更せず、コンテナの環境変数を一括表示しない。
- `.env`、証明書の秘密鍵、Terraformの状態・plan、`.local/`、未加工のスナップショットは
  コミットしない。認証値は環境変数で渡し、コマンド引数に値を含めない。
- フィーチャーブランチで作業し、PRからIssue #1・#3を参照する。
  人間のレビュー・マージ・受入が必要。自動マージ・公開は行わない。
- 失敗と回避策を`docs/troubleshooting-log.md`へ記録し、検証証跡は`docs/TESTING.md`から
  参照する。具体版と未確認範囲を明記する。

- 比較デモは`deck/1-without-auth-plugin.yaml`（認証なし）を先に適用し、
  `deck/2-with-auth-plugin.yaml`（配信・認証あり）へ切り替える。2つを併合・同時適用しない。
  `python3 scripts/demo.py deck <操作> --state <YAMLパス>`で選択する。検証スクリプトは認証あり状態を対象とする。
- `certs/`はKonnect CP接続の相互TLS用なので、ストリーム配信化を理由に削除しない。
