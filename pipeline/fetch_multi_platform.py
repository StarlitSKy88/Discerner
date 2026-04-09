#!/usr/bin/env python3
"""
Creator-to-Agent Pipeline - 多平台支持
支持: B站, YouTube, 小红书, 知乎
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

# 配置
COOKIE_FILE = Path(__file__).parent.parent / "config" / "bilibili_cookies.txt"
WORKSPACE = Path(__file__).parent.parent / "workspace"

PLATFORMS = {
    "bilibili": {
        "pattern": r"(bilibili\.com|space\.bilibili\.com)",
        "extract_uid": r"space\.bilibili\.com/(\d+)",
        "extract_bvid": r"bilibili\.com/video/(BV[\w]+)",
    },
    "youtube": {
        "pattern": r"(youtube\.com|youtu\.be)",
        "extract_video_id": r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/shorts/)([\w-]+)",
        "extract_channel": r"youtube\.com/@([^\s/]+)",
    },
    "xiaohongshu": {
        "pattern": r"xiaohongshu\.com",
        "extract_id": r"xiaohongshu\.com/explore/([a-zA-Z0-9]+)",
    },
    "zhihu": {
        "pattern": r"zhihu\.com",
        "extract_id": r"zhihu\.com/p/(\d+)|zhihu\.com/people/([^\s/]+)",
    },
}

def detect_platform(url: str) -> str:
    """检测URL所属平台"""
    for platform, config in PLATFORMS.items():
        if re.search(config["pattern"], url):
            return platform
    return "unknown"

def extract_bilibili_uid(url: str) -> str:
    """从B站URL提取UID"""
    match = re.search(PLATFORMS["bilibili"]["extract_uid"], url)
    return match.group(1) if match else None

def extract_bilibili_bvid(url: str) -> str:
    """从B站URL提取BV号"""
    match = re.search(PLATFORMS["bilibili"]["extract_bvid"], url)
    return match.group(1) if match else None

def extract_youtube_video_id(url: str) -> str:
    """从YouTube URL提取视频ID"""
    match = re.search(PLATFORMS["youtube"]["extract_video_id"], url)
    return match.group(1) if match else None

def extract_youtube_channel(url: str) -> str:
    """从YouTube URL提取频道名"""
    match = re.search(PLATFORMS["youtube"]["extract_channel"], url)
    return match.group(1) if match else None

def run_yt_dlp(args, timeout=60):
    """运行yt-dlp命令"""
    cmd = ["yt-dlp", "--no-warnings", "--no-check-certificate"] + args
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return result.stdout, result.returncode
    except subprocess.TimeoutExpired:
        return "", -1
    except FileNotFoundError:
        print("❌ yt-dlp 未安装: pip3 install yt-dlp")
        return "", -1

def fetch_bilibili_videos(uid: str) -> list:
    """获取B站UP主所有视频"""
    print(f"📡 正在获取B站 UID={uid} 的视频列表...")
    
    # 使用 --flat-playlist 获取所有视频
    cmd = [
        "--playlist-items", "1:200",
        "--print", "%(id)s",
        f"https://space.bilibili.com/{uid}/upload/video"
    ]
    
    output, code = run_yt_dlp(cmd, timeout=120)
    
    bv_ids = []
    for line in output.strip().split("\n"):
        if line.startswith("BV"):
            bv_ids.append(line)
    
    print(f"✅ 获取到 {len(bv_ids)} 个视频")
    return bv_ids

def fetch_youtube_channel(channel: str) -> list:
    """获取YouTube频道所有视频"""
    print(f"📡 正在获取YouTube @${channel} 的视频列表...")
    
    cmd = [
        "--playlist-items", "1:200",
        "--print", "%(id)s",
        f"https://www.youtube.com/@{channel}/videos"
    ]
    
    output, code = run_yt_dlp(cmd, timeout=120)
    
    video_ids = []
    for line in output.strip().split("\n"):
        if line and not line.startswith("["):
            video_ids.append(line)
    
    print(f"✅ 获取到 {len(video_ids)} 个视频")
    return video_ids

def fetch_bilibili_metadata(bv_ids: list) -> list:
    """批量获取B站视频元数据"""
    print(f"📊 正在获取 {len(bv_ids)} 个视频的元数据...")
    
    videos = []
    for i, bvid in enumerate(bv_ids):
        if (i + 1) % 10 == 0:
            print(f"  进度: {i+1}/{len(bv_ids)}")
        
        cmd = [
            "--print", "%(title)s|%(view_count)s|%(like_count)s|%(duration)s|%(description)s|%(tags)s",
            f"https://www.bilibili.com/video/{bvid}"
        ]
        
        output, code = run_yt_dlp(cmd, timeout=30)
        
        if code == 0 and output:
            parts = output.strip().split("|")
            if len(parts) >= 6:
                videos.append({
                    "bvid": bvid,
                    "title": parts[0],
                    "view_count": int(parts[1]) if parts[1].isdigit() else 0,
                    "like_count": int(parts[2]) if parts[2].isdigit() else 0,
                    "duration": parts[3],
                    "description": parts[4][:500] if len(parts) > 4 else "",
                    "tags": parts[5].split(",") if len(parts) > 5 else [],
                })
    
    return videos

def fetch_youtube_metadata(video_ids: list) -> list:
    """批量获取YouTube视频元数据"""
    print(f"📊 正在获取 {len(video_ids)} 个视频的元数据...")
    
    videos = []
    for i, vid in enumerate(video_ids):
        if (i + 1) % 10 == 0:
            print(f"  进度: {i+1}/{len(video_ids)}")
        
        cmd = [
            "--print", "%(title)s|%(view_count)s|%(like_count)s|%(duration)s|%(description)s|%(channel)s",
            f"https://www.youtube.com/watch?v={vid}"
        ]
        
        output, code = run_yt_dlp(cmd, timeout=30)
        
        if code == 0 and output:
            parts = output.strip().split("|")
            if len(parts) >= 6:
                videos.append({
                    "video_id": vid,
                    "title": parts[0],
                    "view_count": int(parts[1]) if parts[1].isdigit() else 0,
                    "like_count": int(parts[2]) if parts[2].isdigit() else 0,
                    "duration": parts[3],
                    "description": parts[4][:500] if len(parts) > 4 else "",
                    "channel": parts[5] if len(parts) > 5 else "",
                })
    
    return videos

def main():
    parser = argparse.ArgumentParser(description="Creator-to-Agent 多平台爬虫")
    parser.add_argument("url", help="创作者主页/视频URL")
    parser.add_argument("--platform", choices=["bilibili", "youtube", "xiaohongshu", "zhihu"], 
                        help="指定平台（默认自动检测）")
    parser.add_argument("--output", "-o", default=None, help="输出目录")
    
    args = parser.parse_args()
    
    # 检测平台
    platform = args.platform or detect_platform(args.url)
    print(f"🔍 检测平台: {platform}")
    
    if platform == "bilibili":
        uid = extract_bilibili_uid(args.url)
        if not uid:
            print("❌ 无法从URL提取B站UID")
            return
        
        bv_ids = fetch_bilibili_videos(uid)
        if bv_ids:
            videos = fetch_bilibili_metadata(bv_ids)
            
            # 保存
            out_dir = Path(args.output) if args.output else WORKSPACE / f"bilibili_{uid}"
            out_dir.mkdir(parents=True, exist_ok=True)
            
            with open(out_dir / "metadata.json", "w", encoding="utf-8") as f:
                json.dump(videos, f, ensure_ascii=False, indent=2)
            
            print(f"✅ 已保存到 {out_dir / 'metadata.json'}")
    
    elif platform == "youtube":
        channel = extract_youtube_channel(args.url)
        if not channel:
            video_id = extract_youtube_video_id(args.url)
            if video_id:
                channel = video_id  # 单视频
            else:
                print("❌ 无法从URL提取YouTube频道/视频")
                return
        
        video_ids = [channel] if len(channel) < 20 else fetch_youtube_channel(channel)
        
        if video_ids:
            videos = fetch_youtube_metadata(video_ids)
            
            out_dir = Path(args.output) if args.output else WORKSPACE / f"youtube_{channel}"
            out_dir.mkdir(parents=True, exist_ok=True)
            
            with open(out_dir / "metadata.json", "w", encoding="utf-8") as f:
                json.dump(videos, f, ensure_ascii=False, indent=2)
            
            print(f"✅ 已保存到 {out_dir / 'metadata.json'}")
    
    elif platform == "xiaohongshu":
        print("⏳ 小红书支持开发中... (需要Selenium)")
    
    elif platform == "zhihu":
        print("⏳ 知乎支持开发中... (需要登录Token)")
    
    else:
        print(f"❌ 不支持的平台: {args.url}")

if __name__ == "__main__":
    main()