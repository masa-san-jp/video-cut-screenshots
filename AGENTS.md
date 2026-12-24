# AGENTS.md

動画のカット切り替わりごとにスクリーンショットを撮る道具。LLM推論は不要で、すべて決定的なプログラム処理。

## 実行

```bash
pip install -r requirements.txt
python3 cut_screenshots.py <動画URLまたはローカルファイル> -o <出力フォルダ>
```

- 終了コード0で成功。標準出力に保存枚数が出る
- 結果は `<出力フォルダ>/frames/`（PNG）、`contact-sheets/`（36枚ずつの一覧画像）、`index.md`（索引）、`frames-meta.json`（機械可読版）
- 冒頭の黒画面などで重複を拾う場合は `--exclude-times 17.726,19.311` のように除外時刻（秒）を渡す

## テスト

```bash
python3 -m pytest tests/
```

## 注意

- パンや横切る人物・車両で余分に拾うこと、ディゾルブを拾い漏れることがある。枚数を「カット数そのもの」と断定しない
- 元動画の権利は利用側で確認する。この道具は取得と切り出しだけを行う
