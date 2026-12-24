# video-cut-screenshots

動画のカットが切り替わるたびにスクリーンショットを撮る道具。
LLMの推論は使わない。ダウンロード、カット検出、フレーム保存、一覧画像と索引の作成まで、すべて通常のプログラム処理で完結する。同じ動画・同じ設定なら毎回同じ結果になる。

## 使い方

```bash
pip install -r requirements.txt
python3 cut_screenshots.py https://youtu.be/NVK5rWi6sbk -o out --exclude-times 17.726,19.311
```

ローカルファイルも渡せる。

```bash
python3 cut_screenshots.py /path/to/video.mp4 -o out
```

## 出力

- `out/frames/` — カットごとのPNG。ファイル名は `001_00m00.00s.png` の形で、カット開始時刻が入る
- `out/contact-sheets/` — 36枚ずつの一覧画像（番号とカット開始時刻入り）
- `out/index.md` — 索引（カット開始時刻、カットの長さ、撮影フレーム時刻、ファイル名、元動画の該当時刻URL）
- `out/frames-meta.json` — 同じ内容の機械可読版
- `out/source.mp4` — URLから取得した場合の元動画（再実行時は再利用する）

## 仕組み

1. yt-dlpで動画を取得する（ローカルファイルの場合はそのまま使う）
2. PySceneDetectの3種類の検出器でカット位置を拾い、和集合を取る
   - AdaptiveDetector（threshold 3.0）
   - AdaptiveDetector（threshold 2.0）
   - ContentDetector（threshold 27.0）
   0.6秒以内の重複は1つにまとめる
3. 各カット開始から0.6秒後（短いカットはカット長の40%地点）のフレームをPNG保存する
4. 一覧画像と索引を作る

## 実績

『スラム』（1961年、英映画社、33分28秒、https://youtu.be/NVK5rWi6sbk）で351枚を抽出。
`--exclude-times 17.726,19.311` は冒頭の黒画面で重複して拾う2点を除くための、この動画固有の指定。
再実行して351枚・ファイル名が一致することを確認済み（2026-12-24）。

## 注意

- カメラのパンや手前を横切る人物・車両で、余分なフレームを拾うことがある
- ディゾルブ等の緩やかな切り替わりは拾い漏れることがある
- 検出のしきい値や、余分・漏れを許容するかどうかは利用側の判断。処理そのものは決定的

## テスト

```bash
python3 -m pytest tests/
```

色の違う場面を切り替えた合成動画を作り、カット数と出力ファイルが一致するかを見る。
