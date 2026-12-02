# Custom認証プラグインのストリームインストール

Konnectから標準Kong Gatewayイメージへ、二つのLuaプラグインを配信するデモです。
Redisに合成トークンを保存し、作成・参照・更新・削除とBearer認証・識別情報／権限のヘッダー伝播を確認します。

| プラグイン | 役割 |
| --- | --- |
| custom-auth-token | `/token`でトークンを作成・参照・更新・削除 |
| custom-auth-authenticator | `/echo`でBearerトークンを認証し、取得した識別情報・権限を上流へ伝播 |

Gateway **3.16.0.4**、decK **1.70.1**、Terraform **1.15.1**とKonnectプロバイダー
**3.30.0**で、2026-12-02に[26項目の実地検証](docs/TESTING.md)が成功しました。
対象はローカルDP一台・一ワーカー。標準イメージにcustom-authのハンドラーが存在しないこと、
コード更新と基準版への復元でDPを再起動していないこと、DP再起動後の復元を確認済みです。
人間のコードレビュー・マージと利用者の最終受入は未実施です。

## 最短の操作

デモは次の2段階で、同じService・Routeに認証を追加する差を見せます。

1. [deck/1-without-auth-plugin.yaml](deck/1-without-auth-plugin.yaml): 認証なし。`/echo`・`/token`とも上流へ転送します。
2. [deck/2-with-auth-plugin.yaml](deck/2-with-auth-plugin.yaml): Lua配信定義とプラグインを追加。`/echo`を保護し、`/token`をトークン管理APIにします。

各段階のYAMLは同じCP全体の切替用です。2つを同時適用せず、[比較デモ手順](docs/INSTRUCTIONS.md#認証なしから認証ありへ切り替える)の順で使います。
以下の最短操作は認証ありの第2段階です。配信定義は`deck/2-with-auth-plugin.yaml`にあります。
`custom_plugins`にスキーマ・ハンドラーのLua全文、`services`にRoute・プラグインインスタンスの設定を保持します。
Luaは`plugins/`で編集し、renderコマンドはYAMLの生成領域だけを更新します。

先に[構築・再開・終了手順](docs/INSTRUCTIONS.md)で既存CPの採用、既存証明書、
秘密値の供給、リポジトリ専用の固定版decKを準備します。以下はリポジトリ直下で実行します。

```sh
python3 scripts/demo.py render
```

```sh
python3 scripts/demo.py deck validate
```

```sh
python3 scripts/demo.py deck diff
```

専用CPと差分を確認してから適用します。共有CPへ全体同期しないでください。

```sh
python3 scripts/demo.py deck sync
```

```sh
docker compose up -d
```

```sh
python3 scripts/verify.py --lifecycle
```

`--lifecycle`はコード配信、基準版への復元、当デモのDP/Redis停止・復帰を含みます。
通常のCRUD/認証だけならこのフラグを外します。loopbackの入口は
http://127.0.0.1:18000/token と http://127.0.0.1:18000/echo です。
トークン管理APIはローカルデモ用で、外部公開向けの管理認証を備えていません。

## 役割と文書

| 役割 | 編集正本・唯一の管理ツール |
| --- | --- |
| Luaコード・スキーマ | 既存の`plugins/` |
| 定義・プラグインインスタンス・Service・Route | `deck/2-with-auth-plugin.yaml` → decK。Lua変更時はrenderでcustom_pluginsだけ更新 |
| Konnect CP | `infra/terraform/`、既存CPをインポートしてTerraform管理 |
| ローカルDP・Redis・応答確認用サーバー | `docker-compose.yml`、Composeプロジェクト `kong-custom-auth-streaming` |
| 証明書/秘密/生成物 | `certs/`、`.env`、`.local/`、Terraformの状態、Git管理外 |

TerraformにGatewayエンティティを重複定義せず、UIでのスキーマ単独登録も並行しません。
`deck/1-without-auth-plugin.yaml`は認証なし比較用、`deck/2-with-auth-plugin.yaml`は配信定義を含む認証あり状態です。
カスタムイメージ用のビルド資材は撤去済みです。
`certs/tls.crt`・`certs/tls.key`はDPからKonnectへの相互TLS接続に必要なので保持します。
プラグインのローカルインストール用ファイルではありません。

- [構築・操作・停止・初期化](docs/INSTRUCTIONS.md)
- [検証結果と未確認範囲](docs/TESTING.md)
- [API仕様](docs/API.md)
- [要件・配置・管理責務](docs/design-brief.md)
- [方式判断](docs/decisions/0001-streaming-ownership.md)
- [失敗と対処](docs/troubleshooting-log.md)

当デモだけの停止は`docker compose stop`、再開は`docker compose up -d`です。
volume上のデータやリモートのエンティティの除去は手順を先に確認してください。採用した既存CPには
Terraformの`prevent_destroy`を設定しています。新規クラウド資源・一般公開・本番適合は
このデモの実証範囲に含めません。
