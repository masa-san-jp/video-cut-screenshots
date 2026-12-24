import os
import subprocess
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_video(path):
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 10, (160, 120))
    for color in [(0, 0, 255), (0, 255, 0), (255, 0, 0), (255, 255, 255)]:
        frame = np.full((120, 160, 3), color, dtype=np.uint8)
        for _ in range(20):  # 2秒ずつ、計4場面
            writer.write(frame)
    writer.release()


def test_four_scenes(tmp_path):
    video = str(tmp_path / "synthetic.mp4")
    make_video(video)
    out = str(tmp_path / "out")
    result = subprocess.run(
        [sys.executable, os.path.join(ROOT, "cut_screenshots.py"), video, "-o", out],
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    frames = sorted(os.listdir(os.path.join(out, "frames")))
    assert len(frames) == 4, frames
    assert os.path.exists(os.path.join(out, "index.md"))
    assert os.path.exists(os.path.join(out, "frames-meta.json"))
    assert os.listdir(os.path.join(out, "contact-sheets"))
