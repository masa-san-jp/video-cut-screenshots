#!/usr/bin/env python3
"""YouTube動画のカット切り替わりごとにスクリーンショットを撮る。

使い方:
  pip install yt-dlp scenedetect opencv-python-headless
  python3 cut_screenshots.py <動画URLまたはローカルファイル> -o out

やること:
  1. yt-dlpで動画をダウンロードする（最高画質の映像+音声をmp4に結合）
  2. PySceneDetectの3種類の検出器でカット位置を拾い、和集合を取る
     - AdaptiveDetector(threshold=3.0)
     - AdaptiveDetector(threshold=2.0)
     - ContentDetector(threshold=27.0)
     0.6秒以内の重複は1つにまとめる。--exclude-times で指定した時刻は除く
  3. 各カット開始から0.6秒後（短いカットはカット長の40%地点）のフレームをPNG保存する
  4. 36枚ずつの一覧画像（コンタクトシート）と索引Markdownを作る

注意:
  カメラのパンや手前を横切る人物・車両で余分に拾うことがある。
  ディゾルブ等の緩やかな切り替わりは拾い漏れることがある。
"""
import argparse
import json
import os
import subprocess
import sys

import cv2
from scenedetect import SceneManager, open_video
from scenedetect.detectors import AdaptiveDetector, ContentDetector


def download(url, out_dir):
    if os.path.exists(url):  # ローカルファイルはそのまま使う
        return url
    path = os.path.join(out_dir, "source.mp4")
    if not os.path.exists(path):
        subprocess.run(
            [sys.executable, "-m", "yt_dlp", "-f", "bv*+ba/b",
             "--merge-output-format", "mp4", "-o", path, url],
            check=True,
        )
    return path


def detect_cuts(video_path, exclude_times=()):
    detectors = [
        AdaptiveDetector(adaptive_threshold=3.0, min_scene_len=12),
        AdaptiveDetector(adaptive_threshold=2.0, min_scene_len=12),
        ContentDetector(threshold=27.0, min_scene_len=12),
    ]
    all_cuts = []
    for detector in detectors:
        video = open_video(video_path)
        manager = SceneManager()
        manager.auto_downscale = True
        manager.add_detector(detector)
        manager.detect_scenes(video, show_progress=False)
        all_cuts += [round(scene[0].seconds, 3) for scene in manager.get_scene_list()]

    merged = []
    for t in sorted(all_cuts):
        if not merged or t - merged[-1] > 0.6:
            merged.append(t)
    excluded = {round(t, 3) for t in exclude_times}
    return [t for t in merged if t not in excluded]


def fmt_filename_time(x):
    m = int(x // 60)
    return f"{m:02d}m{x - m * 60:05.2f}s"


def fmt_timecode(x):
    m = int(x // 60)
    return f"{m}:{x - m * 60:05.2f}"


def extract(video_path, cuts, out_dir, source_url):
    frames_dir = os.path.join(out_dir, "frames")
    sheets_dir = os.path.join(out_dir, "contact-sheets")
    os.makedirs(frames_dir, exist_ok=True)
    os.makedirs(sheets_dir, exist_ok=True)

    cap = cv2.VideoCapture(video_path)
    duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS)
    meta = []
    for idx, start in enumerate(cuts):
        end = cuts[idx + 1] if idx + 1 < len(cuts) else duration
        length = end - start
        frame_time = start + min(0.6, length * 0.4)
        cap.set(cv2.CAP_PROP_POS_MSEC, frame_time * 1000)
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError(f"フレーム取得失敗: cut={idx + 1} start={start}")
        name = f"{idx + 1:03d}_{fmt_filename_time(start)}.png"
        cv2.imwrite(os.path.join(frames_dir, name), frame,
                    [cv2.IMWRITE_PNG_COMPRESSION, 6])
        meta.append({
            "n": idx + 1,
            "cut_start_sec": start,
            "cut_start": fmt_timecode(start),
            "next_cut_sec": round(end, 3),
            "shot_sec": round(length, 3),
            "frame_time_sec": round(frame_time, 3),
            "frame_time": fmt_timecode(frame_time),
            "file": name,
            "source_url": (f"{source_url}?t={int(start)}" if "?" not in source_url
                           else f"{source_url}&t={int(start)}")
                          if source_url.startswith("http") else None,
        })
    cap.release()

    with open(os.path.join(out_dir, "frames-meta.json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

    # 一覧画像: 36枚ずつ（6x6）、番号とカット開始時刻入り
    for sheet_idx in range(0, len(meta), 36):
        chunk = meta[sheet_idx:sheet_idx + 36]
        rows = []
        for r in range(6):
            cells = []
            for c in range(6):
                i = r * 6 + c
                if i < len(chunk):
                    img = cv2.resize(
                        cv2.imread(os.path.join(frames_dir, chunk[i]["file"])),
                        (320, 240))
                    cv2.rectangle(img, (0, 0), (150, 26), (0, 0, 0), -1)
                    cv2.putText(img, f"{chunk[i]['n']:03d} {chunk[i]['cut_start']}",
                                (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                                (255, 255, 255), 1, cv2.LINE_AA)
                else:
                    img = cv2.resize(
                        cv2.imread(os.path.join(frames_dir, chunk[-1]["file"])),
                        (320, 240)) * 0
                cells.append(img)
            rows.append(cv2.hconcat(cells))
        cv2.imwrite(
            os.path.join(sheets_dir, f"contact-sheet-{sheet_idx // 36 + 1:02d}.jpg"),
            cv2.vconcat(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])

    lines = [f"# カット別スクリーンショット索引", "",
             f"- 元動画：{source_url}",
             f"- 枚数：{len(meta)}枚", "", "## 一覧", ""]
    for m in meta:
        lines.append(
            f"- {m['n']:03d} カット開始 {m['cut_start']}（{m['shot_sec']}秒） "
            f"撮影フレーム {m['frame_time']} frames/{m['file']} {m['source_url'] or ''}")
    with open(os.path.join(out_dir, "index.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="動画のURLまたはローカルファイルのパス")
    parser.add_argument("-o", "--out", default="out", help="出力フォルダ")
    parser.add_argument("--exclude-times", default="",
                        help="除外するカット開始時刻（秒、カンマ区切り）。例: 17.726,19.311")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    video_path = download(args.url, args.out)
    exclude = [float(x) for x in args.exclude_times.split(",") if x.strip()]
    cuts = detect_cuts(video_path, exclude)
    meta = extract(video_path, cuts, args.out, args.url)
    print(f"{len(meta)}枚を {args.out}/frames に保存した")


if __name__ == "__main__":
    main()
