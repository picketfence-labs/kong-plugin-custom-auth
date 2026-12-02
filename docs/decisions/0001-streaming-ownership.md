# 0001: Konnect streamingと管理責務

2026-12-02、実装上の採用。人間review/merge前。

## 判断

既存custom-auth CPをTerraformへimportし、CP metadataだけを管理する。
decKがcustom_pluginsのhandler/schemaと、Plugin instance・Service・Routeを所有する。
Luaを編集正本とし、deck/2-with-auth-plugin.yamlのcustom_plugins生成領域だけを更新する。Service/Route/instance設定は同じYAMLで直接編集する。標準Gateway 3.16.0.4 imageへCPから
コードを配信する。Redis I/Oのため専用DPでlaxを使い、unrestricted Luaには広げない。

既存CPはrepoのendpointと一致し、本人もrepo外に稼働実体がないと確認した。
新Cloud作成は不要。TF planとdecK diffを独立して照合し、CP再作成や二重writerを防ぐ。

## 既存schemaの移行

同名の旧schema-only登録が新しいstreamed定義と衝突した。raw snapshotをprivateに
保存し、専用DPを停止したmaintenance windowで旧instance2件を除去し、旧schema2件を
除去した。その後decKから同名のstreamed定義/instanceを登録し、DPを再開した。
移行中の非認証RouteをDPで公開しない。以後schema/handlerのwriterはdecKへ一本化する。
同じ移行を再実行しない。既存schemaのない新CPではこの除去操作は不要。

## 代替と限界

custom image方式はlegacy参照として保持する。独自moduleやfilesystem等が必要な場合は
再評価するが、今回の四Luaはsetmetatableの小修正でstreamingに適合した。
一台・一workerの実証であり、複数DPのrolling移行、schema互換変更、production負荷は未検証。
一般的なschema変更は新versionを用意し、instance移行と旧version除去をmaintenance中に行う。

## YAML適用ファイルへの更新

2026-12-02、本人の指定で既存deck/2-with-auth-plugin.yamlをstreaming定義込みへ更新。
config/gateway.jsonと.local/kong.jsonを使う二段階の経路を廃止し、decKはこのYAMLを
直接読む。Luaの既存配置は保持し、renderは明示marker内だけを更新する。YAML読取は
固定decKのfile mergeを利用するため、Pythonの追加YAML依存は不要。
