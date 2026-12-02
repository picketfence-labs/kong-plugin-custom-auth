# API仕様

既定のRouteは`/token`と`/echo`。以下はローカルポート18000番の実行例。

## custom-auth-token プラグイン

ダミー Route にアタッチし、トークンを発行/管理する小さな CRUD API。
プラグインがリクエストを終端し**直接レスポンス**します（upstream へはプロキシしない）。
発行されたトークンは後続の `custom-auth-authenticator` でヘッダ認証に使います。

ソース: [plugins/custom-auth-token/kong/plugins/custom-auth-token/](../plugins/custom-auth-token/kong/plugins/custom-auth-token/)
（`handler.lua` / `schema.lua`）

### 操作一覧

ルート例 `/token` にアタッチした場合（パス末尾セグメントを `<token>` として解釈）:

| メソッド | パス | 動作 | 成功時 |
| --- | --- | --- | --- |
| GET | `/token` | 全件の `{ token, user_name }` 一覧 | 200 |
| GET | `/token/<token>` | 該当レコードの詳細 | 200 / 無は 404 |
| POST | `/token` | 新規作成（`token` を UUID 生成） | 201 |
| PUT | `/token` | 更新（`token`を本文またはパスで指定、未存在は404） | 200 |
| DELETE | `/token/<token>` | 削除 | 204 |

その他: 不正 JSON / バリデーション違反 = 400、未対応メソッド = 405、Redis 接続不可 = 502。

### レコード属性

| 属性 | 規則 | 例 |
| --- | --- | --- |
| `token` | UUID（POST 時に自動採番） | `71b5e5f5-…` |
| `user_name` | スペース禁止（重複登録は許可） | `tyamada` |
| `name` | スペース可 | `Taroh Yamada` |
| `department` | スペース禁止 | `sales-tokyo` |
| `scope` | 半角スペース区切りの権限 | `inquiry application cancel order` |

### リクエスト例

```bash
# 作成（token は返り値で初めてクライアントに渡る）
curl -s -X POST http://127.0.0.1:18000/token \
  -H 'Content-Type: application/json' \
  -d '{"user_name":"tyamada","name":"Taroh Yamada","department":"sales-tokyo","scope":"inquiry application cancel order"}'
# -> 201 {"token":"71b5e5f5-...","user_name":"tyamada","name":"Taroh Yamada","department":"sales-tokyo","scope":"inquiry application cancel order"}

curl -s http://127.0.0.1:18000/token                       # 一覧
# 作成応答のtokenを設定する（値を履歴・ログへ残さないこと）
read -r TOKEN
curl -s "http://127.0.0.1:18000/token/$TOKEN"             # 詳細
curl -s -X PUT "http://127.0.0.1:18000/token/$TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"user_name":"tyamada","name":"Taroh Yamada","department":"sales-tokyo","scope":"inquiry order"}'
curl -s -X DELETE "http://127.0.0.1:18000/token/$TOKEN"   # 削除
```

### Redis データ構造

| キー | 型 | 内容 |
| --- | --- | --- |
| `<key_prefix>:token:<token>` | Hash | `user_name` / `name` / `department` / `scope` |
| `<key_prefix>:index` | Hash | field=`token`, value=`user_name`（一覧用インデックス） |

`key_prefix` は既定 `custom-auth`（plugin config で変更可）。一覧は `index` の `HGETALL` 1 回で取得します。

### プラグイン設定（schema）

| フィールド | 既定 | 説明 |
| --- | --- | --- |
| `redis_host` | `redis` | Redis ホスト（compose のサービス名） |
| `redis_port` | `6379` | |
| `redis_password` | （なし） | `{vault://...}` 参照可 |
| `redis_database` | `0` | |
| `redis_timeout` | `2000` | connect/send/read のタイムアウト(ms) |
| `key_prefix` | `custom-auth` | Redis キーの接頭辞 |


---

## custom-auth-authenticator プラグイン

保護対象の Route にアタッチし、リクエストの **Bearer トークン**を Redis で照合する
認証プラグイン。`custom-auth-token` が作成したレコードを参照します。

ソース: [plugins/custom-auth-authenticator/kong/plugins/custom-auth-authenticator/](../plugins/custom-auth-authenticator/kong/plugins/custom-auth-authenticator/)

### 動作

1. `Authorization: Bearer <token>` を取得（無い／`Bearer` 形式でない → **401**）。
2. `<key_prefix>:token:<token>` を Redis で照会（レコード無し → **401**）。
3. 成功時、レコードの各値を upstream ヘッダに設定し、リクエストをプロキシ。
4. `hide_credentials`（既定 true）が有効なら `Authorization` ヘッダを削除して転送。

401 応答には `WWW-Authenticate: Bearer realm="kong"` を付与。Redis 接続不可は 502。

### 付与するヘッダ（既定）

| レコード属性 | ヘッダ（config で変更可） |
| --- | --- |
| `user_name` | `X-Consumer-Username`（`header_username`） |
| `name` | `X-Consumer-Name`（`header_name`） |
| `department` | `X-Consumer-Department`（`header_department`） |
| `scope` | `X-Consumer-Scope`（`header_scope`） |

クライアントが同名ヘッダを送っても、認証成功時に**必ず上書き**するためスプーフィング不可。

### プラグイン設定（schema）

Redis 接続フィールド（`redis_host` / `redis_port` / `redis_password` / `redis_database` /
`redis_timeout` / `key_prefix`）は `custom-auth-token` と同一。**`key_prefix` は両プラグインで
揃える**こと。加えて:

| フィールド | 既定 | 説明 |
| --- | --- | --- |
| `header_username` | `X-Consumer-Username` | user_name を載せるヘッダ |
| `header_name` | `X-Consumer-Name` | name を載せるヘッダ |
| `header_department` | `X-Consumer-Department` | department を載せるヘッダ |
| `header_scope` | `X-Consumer-Scope` | scope を載せるヘッダ |
| `hide_credentials` | `true` | 成功時に `Authorization` を upstream へ転送しない |

### リクエスト例

```bash
# 削除前の発行済みトークンを入力する
read -r TOKEN
curl -s http://127.0.0.1:18000/echo -H "Authorization: Bearer $TOKEN"
# 成功: upstream は X-Consumer-Username/Name/Department/Scope を受け取る
# 失敗: 401 {"message":"invalid token"}
```
