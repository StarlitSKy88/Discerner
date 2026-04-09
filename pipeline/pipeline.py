#!/usr/bin/env python3
"""
creator-to-agent Pipeline - 博主内容 → Agent 自动生成流水线

使用方法:
  python3 pipeline.py <UID> <博主名> [--platform bilibili]
  python3 pipeline.py 385670211 秋芝2046 --platform bilibili
"""

import subprocess
import json
import os
import sys
import time
import re
import typing
from pathlib import Path

# ── 配置 ──────────────────────────────────────────────
WORKSPACE = Path(__file__).parent.parent / "workspace"
YT_DLP_BIN = "/Users/opc/Library/Python/3.9/bin/yt-dlp"
MAX_VIDEOS = 50        # 最大抓取视频数（先抓50个试水）
REQUEST_DELAY = 3      # 请求间隔（秒）
# ──────────────────────────────────────────────────────


def log(msg):
    print(f"[pipeline] {msg}", flush=True)


def run(cmd, timeout=60, check=False):
    """安全执行 shell 命令"""
    log(f"执行: {cmd[:80]}")
    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True, timeout=timeout
    )
    if result.returncode != 0 and check:
        log(f"⚠️  命令失败: {result.stderr[:200]}")
    return result


def get_video_list(uid: str) -> list[dict]:
    """通过 yt-dlp 列出该 UP主所有视频"""
    url = f"https://space.bilibili.com/{uid}/video"
    output_template = (
        "%(title)s|||<{bv}>|||%(duration)s|||"
        "%(view_count)s|||%(upload_date)s|||%(playlist_title)s"
    )
    cmd = [
        YT_DLP_BIN,
        "--flat-playlist",
        "--no-warnings",
        "--print", output_template,
        url
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if result.returncode != 0:
        log(f"❌ yt-dlp 失败（可能被限流）: {result.stderr[:300]}")
        return []

    videos = []
    for line in result.stdout.strip().split("\n"):
        line = line.strip()
        if "|||" not in line:
            continue
        try:
            title_bv, duration, views, date, playlist = line.split("|||")
            # 提取 BV 号
            bv_match = re.search(r"<([A-Za-z0-9]+)>", title_bv)
            bv = bv_match.group(1) if bv_match else ""
            title = title_bv.replace(f"<{bv}>", "").strip()
            videos.append({
                "title": title,
                "bvid": bv,
                "duration": duration,
                "views": views,
                "date": date,
                "url": f"https://www.bilibili.com/video/{bv}/"
            })
        except Exception as e:
            log(f"⚠️  解析行失败: {line[:60]} ({e})")

    return videos


def download_subtitle(bvid: str, output_dir: Path) -> typing.Optional[str]:
    """下载单个视频字幕，返回字幕文件路径"""
    url = f"https://www.bilibili.com/video/{bvid}/"
    # 优先下载字幕，失败则跳过
    cmd = [
        YT_DLP_BIN,
        "--write-subs", "--write-auto-subs",
        "--sub-langs", "zh-Hans,zh,ai-zh",
        "--skip-download",
        "--convert-subs", "vtt",
        "-o", str(output_dir / "%(id)s.%(ext)s"),
        url
    ]
    result = run(" ".join(cmd), timeout=60)
    if result.returncode == 0:
        # 找到生成的字幕文件
        for ext in ["zh-Hans.vtt", "zh.vtt", "ai-zh-Hans.vtt", "vtt"]:
            sub_file = output_dir / f"{bvid}.{ext}"
            if sub_file.exists():
                return str(sub_file)
    return None


def download_video_audio(bvid: str, output_dir: Path) -> typing.Optional[str]:
    """下载视频音频（用于 Whisper 转录）"""
    url = f"https://www.bilibili.com/video/{bvid}/"
    output_path = output_dir / bvid
    cmd = [
        YT_DLP_BIN,
        "-f", "bestaudio/best",
        "--extract-audio",
        "--audio-format", "mp3",
        "--audio-quality", "5",
        "-o", f"{output_path}.%(ext)s",
        url
    ]
    result = run(" ".join(cmd), timeout=120)
    if result.returncode == 0:
        mp3_file = output_dir / f"{bvid}.mp3"
        if mp3_file.exists():
            return str(mp3_file)
    return None


def main():
    if len(sys.argv) < 3:
        print("用法: python3 pipeline.py <UID> <博主名> [--platform bilibili]")
        sys.exit(1)

    uid = sys.argv[1]
    creator_name = sys.argv[2]
    platform = "bilibili"

    log(f"🚀 开始为博主 [{creator_name}] (UID: {uid}) 构建 Agent")

    # 创建工作目录
    creator_dir = WORKSPACE / creator_name
    (creator_dir / "raw").mkdir(parents=True, exist_ok=True)
    (creator_dir / "transcripts").mkdir(parents=True, exist_ok=True)
    (creator_dir / "summaries").mkdir(parents=True, exist_ok=True)
    (creator_dir / "skills").mkdir(parents=True, exist_ok=True)

    # ── 第一步：获取视频列表 ──────────────────────────────
    log("📡 第一步：获取视频列表...")
    videos = get_video_list(uid)
    log(f"   找到 {len(videos)} 个视频（最多处理 {MAX_VIDEOS} 个）")

    if not videos:
        log("❌ 未找到视频，可能是 B站限流，请稍后再试（建议 5 分钟后再运行）")
        log("💡 临时解决方案：在浏览器打开 https://space.bilibili.com/" + uid + "/video")
        log("   然后手动复制视频标题和链接给我，我帮你继续")
        sys.exit(1)

    videos = videos[:MAX_VIDEOS]

    # 保存视频列表
    manifest_path = creator_dir / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(videos, f, ensure_ascii=False, indent=2)
    log(f"   ✅ 视频列表已保存: {manifest_path}")

    # ── 第二步：下载字幕 ─────────────────────────────────
    log("📥 第二步：下载字幕（可跳过无字幕视频）...")
    transcript_count = 0
    for i, video in enumerate(videos):
        bv = video["bvid"]
        transcript_dir = creator_dir / "transcripts" / bv
        transcript_dir.mkdir(parents=True, exist_ok=True)

        sub_file = download_subtitle(bv, transcript_dir)
        if sub_file:
            video["transcript"] = sub_file
            transcript_count += 1
            log(f"   [{i+1}/{len(videos)}] ✅ {video['title'][:30]}... → 字幕已下载")
        else:
            log(f"   [{i+1}/{len(videos)}] ⏭️  {video['title'][:30]}... → 无字幕，跳过")

        time.sleep(REQUEST_DELAY)

    log(f"   ✅ 字幕下载完成：{transcript_count}/{len(videos)} 个有字幕")

    # ── 第三步：保存 manifest 更新 ────────────────────────
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(videos, f, ensure_ascii=False, indent=2)

    # ── 汇总 ──────────────────────────────────────────────
    log("─" * 50)
    log(f"✅ 流水线第一阶段完成！")
    log(f"   博主: {creator_name}")
    log(f"   视频总数: {len(videos)}")
    log(f"   有字幕: {transcript_count}")
    log(f"   素材存放: {creator_dir}")
    log(f"")
    log(f"📋 下一步：")
    log(f"   1. 将 transcripts/ 里的字幕文件交给 AI 进行内容分析")
    log(f"   2. 运行内容分析命令，让我读取并提炼内容")
    log(f"   3. 或者直接把视频链接发给我，我帮你逐个处理")
    log(f"")
    log(f"💡 现在可以把字幕文件路径发给我，或者直接说：")
    log(f"   '帮我分析秋芝2046的所有内容'")
    log(f"   '帮我提炼秋芝2046的核心方法论'")


if __name__ == "__main__":
    main()
