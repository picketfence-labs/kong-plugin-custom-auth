# Custom認証プラグインのストリームインストール

Konnectから標準Kong Gateway imageへ、二つのLuaプラグインを配信するデモです。
Redisに合成トークンを保存し、CRUDとBearer認証・identity/scopeのheader伝播を確認します。

| プラグイン | 役割 |
| --- | --- |
| custom-auth-token | `/token`でトークンを作成・参照・更新・削除 |
| custom-auth-authenticator | `/echo`でBearer tokenを認証し、取得したidentity/scopeをupstreamへ伝播 |

Gateway **3.16.0.4**、decK **1.70.1**、Terraform **1.15.1**とKonnect provider
**3.30.0**で、2026-12-02に[26項目の実地検証](docs/TESTING.md)が成功しました。
対象はlocal DP一台・一worker。標準imageにcustom-authのhandlerが存在しないこと、
コード更新とrollbackでDPを再起動していないこと、DP再起動後の復元を確認済みです。
人間のcode review/mergeと利用者の最終受入は未実施です。

## 最短の操作

先に[構築・再開・終了手順](docs/INSTRUCTIONS.md)で既存CPの採用、既存証明書、
秘密値の供給、repo専用の固定decKを準備します。以下はrepo rootで実行します。

```sh
python3 scripts/demo.py render
```

```sh
python3 scripts/demo.py deck validate
```

```sh
python3 scripts/demo.py deck diff
```

専用CPと差分を確認してから適用します。共有CPへ全体syncしないでください。

```sh
python3 scripts/demo.py deck sync
```

```sh
docker compose up -d
```

```sh
python3 scripts/verify.py --lifecycle
```

`--lifecycle`はコード配信、rollback、当デモのDP/Redis停止・復帰を含みます。
通常のCRUD/認証だけならこのflagを外します。loopbackの入口は
http://127.0.0.1:18000/token と http://127.0.0.1:18000/echo です。
トークン管理APIはlocalデモ用で、外部公開向けの管理認証を備えていません。

## 役割と文書

| 役割 | 編集正本と唯一writer |
| --- | --- |
| Lua code/schema | 既存の`plugins/` |
| 定義・Plugin instance・Service・Route | `config/gateway.json`＋Lua → `scripts/demo.py` → `.local/kong.json` → decK |
| Konnect CP | `infra/terraform/`、既存CPをimportしてTerraform管理 |
| local DP/Redis/既製echo fixture | `docker-compose.yml`、Compose project `kong-custom-auth-streaming` |
| 証明書/秘密/生成物 | `certs/`、`.env`、`.local/`、Terraform state、Git管理外 |

TerraformにGateway entitiesを重複定義せず、旧schema-onlyのUI登録も並行しません。
`Dockerfile`と`deck/`は旧方式の参照用として保持し、既定のstreaming手順では使いません。

- [構築・操作・停止・reset](docs/INSTRUCTIONS.md)
- [検証結果と未確認範囲](docs/TESTING.md)
- [API仕様](docs/API.md)
- [要件・配置・管理責務](docs/design-brief.md)
- [方式判断](docs/decisions/0001-streaming-ownership.md)
- [失敗と対処](docs/troubleshooting-log.md)

当デモだけの停止は`docker compose stop`、再開は`docker compose up -d`です。
volume dataやremote entitiesの除去は手順を先に確認してください。採用した既存CPには
Terraformのprevent_destroyを設定しています。新規Cloud資源・一般公開・本番適合は
このデモの実証範囲に含めません。
