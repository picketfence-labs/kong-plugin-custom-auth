# 構築・操作・停止手順

コマンドはリポジトリ直下で実行する。既存Konnect CPを使い、同名CPを新規作成しない。

## 入力とツール

- Kong Gateway Enterprise 3.16.0.4、decK 1.70.1、Terraform 1.5以上2.0未満、
  公式`kong/konnect`プロバイダー3.30.0を使う。実地検証のTerraformは1.15.1。
  生成・検証スクリプトはPython 3の標準ライブラリーだけを使う。
- 既存の秘密値供給方法で`KONNECT_TOKEN`を環境変数へ設定する。値を引数へ含めない。
- `.env.example`を`.env`へコピーし、既存環境に合わせて入力する。
  `KONNECT_CP_ENDPOINT`・`KONNECT_TP_ENDPOINT`はホスト名のみ。
  `KONG_IMAGE`でGateway版を固定し、`REDIS_PASSWORD`を必ず設定する。
  decKの`KONNECT_CP_NAME`・`KONNECT_SERVER_URL`は同じCP・リージョンを指定する。
  ローカルの既定ポートは18000・18443・18100。
  同名変数はプロセスの環境変数が`.env`より優先される。
- 既存の`certs/tls.crt`・`certs/tls.key`でDPをCPへ相互TLS接続する。
  Composeが`certs/`を読み取り専用でマウントし、`KONG_CLUSTER_CERT`・`KONG_CLUSTER_CERT_KEY`から参照する。
  ストリーム配信でもこの接続は必要。通常の構築で削除・再発行せず、秘密鍵をコミットしない。

[公式decK v1.70.1リリース](https://github.com/Kong/deck/releases/tag/v1.70.1)から
ホストOS・CPUに合う配布物を取得する。同リリースの`checksums.txt`でSHA-256を照合し、
`deck`だけを`.local/bin/deck`へ展開する。グローバルのdecKは上書きしない。
このスクリプトはリポジトリ専用バイナリーを使う。

## 既存CPをTerraform管理へ採用する

```sh
terraform -chdir=infra/terraform init
```

```sh
terraform -chdir=infra/terraform import konnect_gateway_control_plane.demo CONTROL_PLANE_ID
```

`CONTROL_PLANE_ID`を既存CPのIDに置き換える。インポートは未管理の場合に一度だけ行い、
すでにstateへ登録済みなら繰り返さない。モジュールはCPの削除を防止し、
Gatewayエンティティを定義しない。

```sh
terraform -chdir=infra/terraform plan
```

出力が`.env`の接続先・リージョン・CP名と一致し、差分なしであることを確認する。
stateはコミットしない。別環境を使う際は、そのCP・state・入力を明示的に選ぶ。

## 認証なしから認証ありへ切り替える

前提のCP・証明書・ツールを準備したら、同じ専用CPで段階ごとにYAMLを切り替える。
2ファイルは併合・同時適用しない。どちらもCP全体の状態を表すため、対象と削除差分を確認する。

### 第1段階: 認証なし

```sh
python3 scripts/demo.py deck validate --state deck/1-without-auth-plugin.yaml
```

```sh
python3 scripts/demo.py deck diff --state deck/1-without-auth-plugin.yaml
```

認証あり状態から戻す場合、インスタンス2件と配信定義2件の削除が意図した差分となる。
Service・Route・接続先は変えない。確認後に同期する。

```sh
python3 scripts/demo.py deck sync --state deck/1-without-auth-plugin.yaml
```

```sh
docker compose up -d
```

```sh
curl -i http://127.0.0.1:18000/echo
```

Bearerなしで200となり、echoの応答を確認する。`/token`も上流へ転送され、トークン管理APIにはならない。
同じ`--state`を指定したdiffで差分0を確認する。`scripts/verify.py`は第2段階用なので、この段階では使わない。

### 第2段階: 配信定義と認証を追加

続く「プラグインをストリーム配信する」のvalidate・diff・syncを実行する。
`--state`を省略した既定ファイルは`deck/2-with-auth-plugin.yaml`。
配信定義2件・インスタンス2件の追加を確認し、同期後に同じBearerなしの`/echo`が401になることを示す。
`/token`はトークン管理APIとなり、そこで発行したBearerを使うと`/echo`が200になる。
最後に`python3 scripts/verify.py`と同じYAMLのdiffで確認する。

## プラグインをストリーム配信する

適用ファイルは`deck/2-with-auth-plugin.yaml`。
`custom_plugins`にスキーマ・ハンドラーのLua全文、`services`配下に
Service・Route・プラグインインスタンスの設定を保持する。
エンティティ設定はこのYAMLで直接編集する。
`plugins/`のLuaを変更した際は、次のコマンドで生成領域だけを更新する。

```sh
python3 scripts/demo.py render
```

```sh
python3 scripts/demo.py deck validate
```

```sh
python3 scripts/demo.py deck diff
```

このデモは専用CPのGateway設定全体を管理する。
同期前に対象とすべての削除差分を確認し、共有CPへ全体同期しない。

```sh
python3 scripts/demo.py deck sync
```

```sh
docker compose up -d
```

```sh
python3 scripts/verify.py
```

CPへのコード更新と、このデモのDP・Redisの停止再開まで行う場合だけ、
`--lifecycle`を指定する。検証終了時には`finally`処理で基準定義へ復元する。

```sh
python3 scripts/verify.py --lifecycle
```

同じdecK diffとTerraform planを再実行する。同期成功だけを検証完了にしない。
YAMLにはコード・スキーマとVault参照を含め、秘密値は含めない。
スクリプトはこのYAMLを直接decKへ渡すため、適用用JSONの生成は不要。
固定版decKを直接使う場合も、認証値は既存の環境変数から渡す。

```sh
DECK_KONNECT_TOKEN="$KONNECT_TOKEN" .local/bin/deck --analytics=false gateway diff deck/2-with-auth-plugin.yaml --include-plugin-definitions
```

`gateway sync`も、差分確認後に同じファイル・フラグを使う。

## 停止・再開・初期化

```sh
docker compose stop
```

```sh
docker compose up -d
```

`docker compose down`はこのプロジェクトのコンテナ・ネットワークを除去し、
Redisのvolumeデータを保持する。`down -v`はトークンデータも削除するため、
意図して初期化する場合だけ使う。Docker全体のpruneは行わない。
停止だけではKonnectのCP・エンティティは削除されない。

リモートを整理する場合は、プラグインインスタンス、ストリーム配信定義の順に除去し、
その後でDPのストリーム配信を無効にする。共有資源は除外する。
採用済みCPは保持する。Terraformの`prevent_destroy`は意図した保護である。
移行失敗時は、確認済みの基準版から対応するスキーマ・ハンドラー・設定をまとめて復元する。

トークン管理APIはローカルloopback向けのデモ。
外部公開や本番利用を検討する場合は、別途適切な管理認証が必要となる。
