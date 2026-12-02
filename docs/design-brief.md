# 設計書

## 目的と範囲

Kong Gateway 3.16.0.4でKonnectのCustom plugin streamingを使い、Redis上の
トークンCRUDとBearer認証を実演する。2026-12-02に利用者が実装・この環境での実地検証を
依頼し、このリポジトリが環境の全体であると確認した。
作業契約は[親Issue #1](https://github.com/picketfence-labs/kong-plugin-custom-auth/issues/1)と
[実装Issue #3](https://github.com/picketfence-labs/kong-plugin-custom-auth/issues/3)。
本番運用・汎用OSSとしての保証は対象外。

## 役割・配置・管理責務

| 役割・資源 | 正本・唯一の管理担当 |
| --- | --- |
| 利用者向け入口 | README.md → docs/INSTRUCTIONS.md → docs/TESTING.md |
| エージェント向け入口・要件 | AGENTS.md → 本設計書 → 操作手順・検証・対処記録 |
| Luaコード・スキーマ | plugins/。リポジトリの開発担当が編集 |
| Gateway比較デモの状態 | deck/1-without-auth-plugin.yaml（認証なし）とdeck/2-with-auth-plugin.yaml（配信・認証あり）をdecKで切替。scripts/demo.pyは2のLua生成領域だけを更新 |
| Konnect CP | infra/terraform/ → 公式kong/konnectプロバイダー。既存CPをインポート |
| DP・Redis・応答確認用サーバー | docker-compose.yml → Composeプロジェクトkong-custom-auth-streaming |
| CP/DP間の相互TLS | 所有者が既存certs/tls.crt・tls.keyを安全に供給。Terraform・decKでは管理しない |
| 検証出力・スナップショット・ツール | .local/。Git管理外で、設定の編集正本にはしない |

既存CP名は`custom-auth`。TerraformはCP自体の属性だけを管理し、decKが
`custom_plugins`のスキーマ・ハンドラーと`plugins`のインスタンス・設定を管理する。
UIからの並行スキーマ登録や、TerraformでのGatewayエンティティ重複定義は行わない。

## 標準と配置上の判断

適用標準は`demo-repo/v0.1`。2026-12-02にLabs Vaultの現行RULES
「デモとArchifyの必須参照」、`02-Areas/デモ環境リポジトリ標準.md`、Demo Intake、
共通構成・文書規約、構成recipe、再利用カタログを参照した。
Vaultへ接続できない環境でも必要条件が分かるよう、本設計書に要点を保持する。
採用構成はTerraform＋decK＋ローカルCompose DP。

既存の`plugins/`配置と`deck/`入口を維持する。
認証なしの`deck/1-without-auth-plugin.yaml`を先に適用し、`deck/2-with-auth-plugin.yaml`へ切り替えて認証追加の差を示す。
2ファイルは同じCPの代替状態で、同時適用しない。Service・Route・ローカルechoの設定を揃え、1には配信定義・インスタンスを含めない。
2はエンティティ設定を直接編集し、区切りコメント内の`custom_plugins`だけをLuaから生成する。別のJSON設定正本は置かない。
Terraformは`infra/terraform/`へ配置する。
カスタムイメージ用Dockerfile・.dockerignoreは削除済み。
利用者の追加指示でdeck/1-without-auth-plugin.yamlは認証なし比較用として復元した。カスタムイメージ方式の資材ではない。

独自UI、独自業務API、labkit、構成図は対象なし。
応答確認には既製のechoイメージを使い、未使用のフロントエンドやBFFは作成しない。
今回の日本語化・整理では`plugins/`を変更しない。YAML内のLuaはその複製なので、
元コードのコメントも含めて一致を維持する。検証結果JSONは実行時の証跡として保持する。

## 実行環境と秘密値

標準Gatewayイメージにはcustom-authのローカルコードを入れず、`KONG_PLUGINS=bundled`を使う。
`custom_plugin_streaming_enabled`を有効にし、Redis I/Oのため`untrusted_lua=lax`を使う。
専用DPのNginxワーカーは一つ。loopbackの18000・18443・18100番を使い、
別のローカルAI Gatewayを変更しない。Redisのポートはホストへ公開しない。

Composeはリポジトリ直下の`.env`を読み、指定された変数だけをコンテナへ渡す。
`KONNECT_TOKEN`はホスト側でTerraform・decKへ渡す。
`REDIS_PASSWORD`はRedis・DPへ渡し、Gateway設定には環境変数Vault参照を使う。
ブラウザーへ秘密値を渡さず、展開済みCompose設定や全環境変数を表示しない。

## 受入・復元

適用するファイルを検証し、decKの差分を確認してから専用CPへ同期する。
CRUD、認証値の欠落・不正、ヘッダー偽装防止、Redis障害、DP無再起動のコード更新と
元定義への復元、DP再起動後の復元を確認する。CPでの受理だけを成功にしない。
変更前のスナップショットは非公開で保持する。
Terraformのインポート・planでCP変更なし、decKでも独立して差分なしを確認する。
検証済みの基準状態を利用者向けに保持し、停止・初期化手順を示す。

新規クラウド資源、認証変更、一般公開、マージ、他のコンテナ変更は含まない。
PRのレビュー・受入は人間が行う。一台・一ワーカーの実証から、複数ノード・
複数ワーカー・本番互換性を保証しない。
