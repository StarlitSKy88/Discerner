#!/usr/bin/env python3
"""
批量下载秋芝2046所有视频字幕
"""
import subprocess
import time
import re
from pathlib import Path

# B站 Cookie 文件路径
COOKIE_FILE = Path(__file__).parent.parent / "config" / "bilibili_cookies.txt"
RAW_DIR = Path(__file__).parent.parent / "workspace" / "秋芝2046" / "raw"
YTDLP = "/Users/opc/Library/Python/3.9/bin/yt-dlp"

# 秋芝2046 UID
UID = "385670211"

# 82个视频 BV 号（从 yt-dlp --flat-playlist 抓取）
BVIDS = [
    "BV1WxXZBKE4A","BV1Mq9JBMEps","BV1kdXQBnEmR","BV1Rew3z1EUq","BV1mYPSzmEkV",
    "BV13yP5zWEMT","BV1MiZvBZENQ","BV1EnZNB4E4V","BV1duFrztESM","BV1G3FNznEiS",
    "BV1no6jBSEnc","BV1gKiEBZEHq","BV1ibvhBqEmp","BV13fvrBoEGo","BV1sgBSBVEUA",
    "BV14HmSBMEkw","BV1ZqmmBJEmP","BV1ZY2tB4ERH","BV1BHUwBdEpq","BV1HdynBrEes",
    "BV1ejyGBKENz","BV12is1zQELH","BV1kMWXzcER2","BV1Rz4iz1Exz","BV16cx4zoErH",
    "BV1HeJQzSEHW","BV1CHaGzBEMc","BV1xseJzqEBv","BV1zqeMzfEiQ","BV11xbazdE9M",
    "BV1Hgt1zHE9J","BV1HatvzxELB","BV12i8yzhEhC","BV1gvuEzyEHB","BV1c1GHzLE7x",
    "BV1VP3EzXE2o","BV1KSKwzJEEV","BV1BrMizzEvj","BV1FFMmzMEKj","BV1rmTizrETR",
    "BV1JCjdzJEBY","BV1pFjxzTEd5","BV1WzJcz5Eij","BV186LqzyEEZ","BV1Hh5DzNEQF",
    "BV1HFd6YhErb","BV1x5R2YHEeF","BV1S6R9Y2EtP","BV1yto9YkEtL","BV1tWZTYXEQH",
    "BV18PXCYyEbt","BV17fX5Y5Ecv","BV1YpRsYiENZ","BV1CW9JYqECx","BV1rX93YyEqG",
    "BV1HtP7epE7b","BV1oTPvefEHQ","BV1GaAxeZEi8","BV1LEKMexEV7","BV1SoNUeoEsU",
    "BV12QPme7EN9","BV1EBFSecEM6","BV1TKf2YaEs1","BV1vzw5e8EgF","BV1KFrYY7ErP",
    "BV1Vq6HYbEfT","BV1rRCVYREFm","BV11sD5YSEGz","BV1g3mjY4Ed4","BV1HN1yY7EKD",
    "BV1Mr4MewEY5","BV1e3t4etExj","BV1yEtuefEpQ","BV1h5tweJEgX","BV1xtsJeXEX4",
    "BV1Um421g7NM","BV1Ay411B7rx","BV1HS421R7oL","BV1jJ4m1M7an","BV1ib421E7Sy",
    "BV1zZ421T7Ep","BV1CC41137su","BV1av421i7aU","BV1gC4y1k75Z","BV1Ki4y1i7ku",
    "BV17T4y1H7yJ"
]

def run(cmd, timeout=60):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return result.returncode, result.stdout, result.stderr

def download_subtitle(bvid):
    """下载单个视频字幕"""
    url = f"https://www.bilibili.com/video/{bvid}/"
    cmd = [
        YTDLP,
        "--cookies", str(COOKIE_FILE),
        "--write-subs", "--write-auto-subs",
        "--sub-langs", "zh-Hans,zh,ai-zh",
        "--skip-download",
        "--no-warnings",
        "-o", str(RAW_DIR / f"{bvid}.%(ext)s"),
        url
    ]
    rc, out, err = run(" ".join(cmd), timeout=60)
    has_sub = any(f"{bvid}." in f for f in RAW_DIR.glob(f"{bvid}.*.srt"))
    status = "✓ 字幕" if has_sub else "✗ 无字幕"
    return has_sub, rc, out + err

def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"📂 输出目录: {RAW_DIR}")
    print(f"🎬 共 {len(BVIDS)} 个视频\n")

    results = []
    for i, bvid in enumerate(BVIDS, 1):
        # 检查是否已有字幕
        existing = list(RAW_DIR.glob(f"{bvid}.*.srt"))
        if existing:
            print(f"[{i}/{len(BVIDS)}] {bvid} → 已有字幕 ✓ ({existing[0].name})")
            results.append((bvid, True, "已有"))
            continue

        print(f"[{i}/{len(BVIDS)}] {bvid} → 下载中...", end=" ", flush=True)
        has_sub, rc, msg = download_subtitle(bvid)
        print("✓ 字幕" if has_sub else "✗ 无字幕")

        if not has_sub and rc != 0 and "412" in msg:
            print(f"    ⚠️ 412限流，等待60秒...")
            time.sleep(60)
            has_sub2, _, _ = download_subtitle(bvid)
            print(f"    重试结果: {'✓ 字幕' if has_sub2 else '✗ 仍无字幕'}")
            results.append((bvid, has_sub2, "重试"))
        else:
            results.append((bvid, has_sub, "首次"))

        time.sleep(2)  # 礼貌限速

    # 统计
    ok = sum(1 for r in results if r[1])
    print(f"\n✅ 完成: {ok}/{len(BVIDS)} 个视频有字幕")

    # 列出所有字幕文件
    subs = sorted(RAW_DIR.glob("*.srt"))
    print(f"\n📋 字幕文件列表 ({len(subs)} 个):")
    for s in subs:
        size = s.stat().st_size
        print(f"  {s.name} ({size//1024}KB)")

if __name__ == "__main__":
    main()
