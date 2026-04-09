#!/usr/bin/env python3
"""
Creator-to-Agent 一键工具箱
===========================
用法:
  python3 creator-to-agent.py <URL或命令> [选项]

示例:
  python3 creator-to-agent.py https://space.bilibili.com/385670211
  python3 creator-to-agent.py https://www.youtube.com/@Tech频道
  python3 creator-to-agent.py list
  python3 creator-to-agent.py sync 秋芝2046
  python3 creator-to-agent.py knowledge-graph 秋芝2046
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime

# ═══════════════════════════════════════════════════════════
# 常量
# ═══════════════════════════════════════════════════════════

APP_DIR = Path(__file__).parent.resolve()
WORKSPACE = APP_DIR / "workspace"
CONFIG_DIR = APP_DIR / "config"
COOKIES = CONFIG_DIR / "bilibili_cookies.txt"

BANNER = """
╔══════════════════════════════════════════════════════╗
║        Creator-to-Agent  一站式工具箱               ║
║  把任意创作者内容 → 变成你的专属AI助手               ║
╚══════════════════════════════════════════════════════╝
"""

# ═══════════════════════════════════════════════════════════
# 平台检测
# ═══════════════════════════════════════════════════════════

PLATFORMS = {
    "bilibili": {
        "domains": ["bilibili.com", "b23.tv"],
        "home_pattern": r"space\.bilibili\.com/(\d+)",
        "video_pattern": r"bilibili\.com/video/(BV[\w]+)",
        "cookie_needed": True,
    },
    "youtube": {
        "domains": ["youtube.com", "youtu.be"],
        "home_pattern": r"youtube\.com/@([^\s/?]+)|youtube\.com/channel/([\w-]+)",
        "video_pattern": r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/shorts/)([\w-]+)",
        "cookie_needed": False,
    },
    "xiaohongshu": {
        "domains": ["xiaohongshu.com", "xhslink.com"],
        "home_pattern": r"xiaohongshu\.com/user/profile/([\w]+)",
        "cookie_needed": True,
    },
    "zhihu": {
        "domains": ["zhihu.com"],
        "home_pattern": r"zhihu\.com/people/([^\s/?]+)",
        "cookie_needed": True,
    },
}

def detect_platform(url: str) -> tuple:
    """检测URL平台，返回 (platform, uid_or_id)"""
    for platform, cfg in PLATFORMS.items():
        for domain in cfg["domains"]:
            if domain in url:
                # 提取ID
                if "home_pattern" in cfg:
                    m = re.search(cfg["home_pattern"], url)
                    if m:
                        uid = m.group(1) or m.group(2) or m.group(0)
                        return platform, uid
                if "video_pattern" in cfg:
                    m = re.search(cfg["video_pattern"], url)
                    if m:
                        return platform, m.group(1)
                return platform, None
    return None, None

# ═══════════════════════════════════════════════════════════
# 视频列表获取
# ═══════════════════════════════════════════════════════════

def get_bilibili_videos(uid: str, cookies: Path = None) -> list:
    """获取B站UP主所有视频BV号"""
    print(f"📡 获取B站 UID={uid} 的视频列表...")
    
    cookie_arg = ["--cookies", str(cookies)] if cookies and cookies.exists() else []
    
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--playlist-items", "1:200",
        "--print", "%(id)s",
        "--no-warnings",
        f"https://space.bilibili.com/{uid}/upload/video"
    ] + cookie_arg
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        bv_ids = [l.strip() for l in result.stdout.split("\n") if l.strip().startswith("BV")]
        print(f"✅ 获取到 {len(bv_ids)} 个视频")
        return bv_ids
    except Exception as e:
        print(f"❌ 获取失败: {e}")
        return []

def get_youtube_videos(channel: str) -> list:
    """获取YouTube频道所有视频"""
    print(f"📡 获取YouTube @{channel} 的视频列表...")
    
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--playlist-items", "1:200",
        "--print", "%(id)s",
        "--no-warnings",
        f"https://www.youtube.com/@{channel}/videos"
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        video_ids = [l.strip() for l in result.stdout.split("\n") 
                     if l.strip() and not l.strip().startswith("[")]
        print(f"✅ 获取到 {len(video_ids)} 个视频")
        return video_ids
    except Exception as e:
        print(f"❌ 获取失败: {e}")
        return []

# ═══════════════════════════════════════════════════════════
# 元数据抓取
# ═══════════════════════════════════════════════════════════

def fetch_metadata(videos: list, platform: str, cookies: Path = None) -> list:
    """批量获取视频元数据"""
    print(f"📊 获取 {len(videos)} 个视频的元数据...")
    
    results = []
    for i, vid in enumerate(videos):
        if (i + 1) % 10 == 0:
            print(f"  进度: {i+1}/{len(videos)}")
        
        meta = fetch_single_metadata(vid, platform, cookies)
        if meta:
            results.append(meta)
        time.sleep(0.3)
    
    return results

def fetch_single_metadata(vid: str, platform: str, cookies: Path = None) -> dict:
    """获取单个视频元数据"""
    if platform == "bilibili":
        url = f"https://www.bilibili.com/video/{vid}"
    elif platform == "youtube":
        url = f"https://www.youtube.com/watch?v={vid}"
    else:
        return None
    
    cookie_arg = ["--cookies", str(cookies)] if cookies and cookies.exists() else []
    
    cmd = [
        "yt-dlp", "--no-warnings", "--no-playlist",
        "--print", "%(title)s|%(view_count)s|%(like_count)s|%(duration)s|%(description)s|%(tags)s|%(upload_date)s",
        url
    ] + cookie_arg
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return None
        
        parts = result.stdout.strip().split("|")
        if len(parts) < 2:
            return None
        
        meta = {
            "platform": platform,
            "vid": vid,
            "title": parts[0].strip() if len(parts) > 0 else "",
            "view_count": int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0,
            "like_count": int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0,
            "duration": parts[3] if len(parts) > 3 else "",
            "description": (parts[4] or "")[:500].strip(),
            "tags": (parts[5] or "").split(",") if len(parts) > 5 and parts[5] else [],
            "upload_date": parts[6] if len(parts) > 6 else "",
            "url": f"https://www.youtube.com/watch?v={vid}" if platform == "youtube" else f"https://www.bilibili.com/video/{vid}/",
            "fetched_at": datetime.now().isoformat()
        }
        return meta
    except:
        return None

# ═══════════════════════════════════════════════════════════
# 分类 & 标签
# ═══════════════════════════════════════════════════════════

def classify_videos(videos: list) -> list:
    """给视频打分类标签"""
    categories = {
        "AI对话": ["豆包","DeepSeek","ChatGPT","Claude","Kimi","文心","通义","GPT","Gemini","Grok"],
        "AI编程": ["Cursor","Claude Code","API","编程","Python","RAG","Huggingface","Ollama"],
        "AI创作": ["Nano Banana","Flux","Midjourney","Veo","Runway","AI视频","AI生图"],
        "Agent": ["Agent","MCP","n8n","智能体","工作流","自动化"],
        "AI热点": ["GPT5","o1","R1","Gemini 3","Grok","诺贝尔","AI春晚","失业"],
        "AI创意": ["作曲","电影","道长","诗人","生活"]
    }
    
    results = []
    for v in videos:
        text = v.get("title","") + v.get("description","") + " ".join(v.get("tags",[]))
        cats = [cat for cat, kws in categories.items() if any(k in text for k in kws)]
        if not cats:
            cats = ["AI工具"]
        v["categories"] = cats
        results.append(v)
    
    return results

# ═══════════════════════════════════════════════════════════
# 生成输出
# ═══════════════════════════════════════════════════════════

def generate_outputs(workspace: Path, videos: list):
    """生成所有输出文件"""
    workspace.mkdir(parents=True, exist_ok=True)
    
    # 1. metadata.json
    with open(workspace / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(videos, f, ensure_ascii=False, indent=2)
    
    # 2. video-index.json
    index = [{
        "bvid": v["vid"],
        "title": v["title"],
        "views": v.get("view_count", 0),
        "likes": v.get("like_count", 0),
        "categories": v.get("categories", []),
        "tags": v.get("tags", []),
        "duration": v.get("duration", ""),
        "upload_date": v.get("upload_date", ""),
        "url": v.get("url", "")
    } for v in videos]
    with open(workspace / "video-index.json", "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    
    # 3. 统计
    total_views = sum(v.get("view_count", 0) for v in videos)
    total_likes = sum(v.get("like_count", 0) for v in videos)
    
    # 4. SKILL.md
    top10 = sorted(videos, key=lambda x: -x.get("view_count", 0))[:10]
    skill_md = f"""# {workspace.name} AI助手

> 基于{workspace.name}的{len(videos)}个视频内容生成的专属AI助手

## 身份
{workspace.name} — {videos[0].get('platform', 'unknown')}创作者，共{videos[0].get('platform','')}{len(videos)}个视频，{total_views/10000:.0f}万播放，{total_likes/10000:.0f}万点赞。

## 核心能力
- AI工具横向对比 & 推荐
- 实操教程（{', '.join(set(sum([v.get('categories',[]) for v in videos[:20]], [])))}）
- 热点解读 & 前沿追踪
- 实用技巧 & 避坑指南

## TOP 10 视频
| 播放 | 标题 |
|------|------|
"""
    for v in top10:
        skill_md += f"| {v.get('view_count',0):,} | {v['title']} |\n"
    
    skill_md += f"""
## 数据来源
- 元数据: `{workspace}/metadata.json`
- 视频索引: `{workspace}/video-index.json`
- 生成时间: {datetime.now().strftime('%Y-%m-%d')}
"""
    with open(workspace / "SKILL.md", "w", encoding="utf-8") as f:
        f.write(skill_md)
    
    print(f"💾 已生成: metadata.json, video-index.json, SKILL.md")

def build_knowledge_graph(videos: list, output_dir: Path):
    """构建知识图谱"""
    print("🧠 构建知识图谱...")
    
    tools = {}
    categories = {
        "AI对话": ["豆包","DeepSeek","ChatGPT","Claude","Kimi","文心","通义","GPT","Gemini","Grok"],
        "AI编程": ["Cursor","Claude Code","API","编程","RAG","Huggingface","Ollama"],
        "AI创作": ["Nano Banana","Flux","Midjourney","Veo","Runway","AI视频","AI生图"],
        "Agent": ["Agent","MCP","n8n","智能体","工作流","自动化"],
        "AI热点": ["GPT","o1","R1","Gemini","诺贝尔","AI春晚","失业"]
    }
    
    for v in videos:
        text = v.get("title","") + v.get("description","") + " ".join(v.get("tags",[]))
        for cat, kws in categories.items():
            for tool in kws:
                if tool in text:
                    if tool not in tools:
                        tools[tool] = {"count":0,"category":cat,"videos":[]}
                    tools[tool]["count"] += 1
                    if len(tools[tool]["videos"]) < 3:
                        tools[tool]["videos"].append({"vid":v["vid"],"title":v["title"]})
    
    nodes = [{"id":t,"label":t,"category":i["category"],"count":i["count"],"videos":i["videos"]} 
             for t,i in sorted(tools.items(), key=lambda x:-x[1]["count"])]
    
    edges = []
    cat_groups = {}
    for t, i in tools.items():
        c = i["category"]
        cat_groups.setdefault(c, []).append(t)
    for cat, group in cat_groups.items():
        for i, t1 in enumerate(group):
            for t2 in group[i+1:]:
                edges.append({"source":t1,"target":t2,"relation":"同领域"})
    
    graph = {
        "nodes": nodes,
        "edges": edges,
        "stats": {"total_tools": len(tools), "total_videos": len(videos),
                  "categories": list(cat_groups.keys())},
        "top_tools": sorted(tools.items(), key=lambda x:-x[1]["count"])[:20]
    }
    
    kg_dir = output_dir / "knowledge-graph"
    kg_dir.mkdir(exist_ok=True)
    with open(kg_dir/"knowledge-graph.json", "w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 知识图谱: {len(nodes)}个节点, {len(edges)}条边")

# ═══════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="Creator-to-Agent 一键工具箱",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python3 creator-to-agent.py https://space.bilibili.com/385670211
  python3 creator-to-agent.py https://www.youtube.com/@TechCreator
  python3 creator-to-agent.py list
  python3 creator-to-agent.py sync 秋芝2046
  python3 creator-to-agent.py kg 秋芝2046
  python3 creator-to-agent.py setup-cron 秋芝2046
        """
    )
    parser.add_argument("target", nargs="?", help="创作者URL或命令")
    parser.add_argument("--name", "-n", help="输出目录名（默认从URL提取）")
    parser.add_argument("--cookies", "-c", help="Cookie文件路径")
    parser.add_argument("--skip-kg", action="store_true", help="跳过知识图谱")
    parser.add_argument("--platform", choices=["bilibili","youtube"], help="强制指定平台")
    
    args = parser.parse_args()
    
    print(BANNER)
    
    # ── 内置命令 ──────────────────────────────────────
    if args.target == "list":
        print("📂 已收录的创作者:")
        for d in sorted(WORKSPACE.glob("*")):
            if d.is_dir() and (d / "metadata.json").exists():
                with open(d / "metadata.json") as f:
                    count = len(json.load(f))
                print(f"  • {d.name} ({count}个视频)")
        return
    
    if args.target and args.target.startswith("sync"):
        creator = args.target.replace("sync","").strip() or (args.name or "秋芝2046")
        print(f"🔄 增量同步: {creator}")
        from pipeline.auto_sync import incremental_sync
        result = incremental_sync(creator, cookies_path=args.cookies)
        print(f"✅ 完成: {result}")
        return
    
    if args.target and args.target.startswith("kg"):
        creator = args.target.replace("kg","").strip() or (args.name or "秋芝2046")
        print(f"🧠 构建知识图谱: {creator}")
        ws = WORKSPACE / creator
        if not (ws / "metadata.json").exists():
            print(f"❌ 未找到: {ws}")
            return
        with open(ws / "metadata.json") as f:
            videos = json.load(f)
        videos = classify_videos(videos)
        build_knowledge_graph(videos, ws)
        return
    
    if args.target and args.target.startswith("setup-cron"):
        creator = args.target.replace("setup-cron","").strip() or (args.name or "秋芝2046")
        from pipeline.auto_sync import setup_cron
        entry = setup_cron(creator)
        print(f"⏰ Cron已设置:\n{entry}")
        return
    
    # ── URL处理 ────────────────────────────────────────
    if not args.target:
        parser.print_help()
        return
    
    url = args.target
    platform, uid = detect_platform(url)
    
    if not platform:
        print(f"❌ 不支持的平台: {url}")
        print("支持的平台: Bilibili, YouTube")
        return
    
    if not uid:
        print(f"❌ 无法从URL提取ID: {url}")
        return
    
    # 平台检查
    if platform == "bilibili" and not (args.cookies or COOKIES.exists()):
        print("⚠️ B站需要Cookie。提供方式:")
        print("  1. 浏览器登录B站后导出cookies")
        print("  2. 保存到: config/bilibili_cookies.txt")
        print("  3. 或使用: --cookies <path>")
        return
    
    cookies = Path(args.cookies) if args.cookies else COOKIES
    
    # 目录名
    name = args.name or uid
    if name == uid and platform == "bilibili":
        # 尝试从URL提取名字
        name = f"bilibili_{uid}"
    elif name == uid and platform == "youtube":
        name = f"youtube_{uid.replace('@','')}"
    
    workspace = WORKSPACE / name
    print(f"\n🔍 平台: {platform}")
    print(f"👤 ID: {uid}")
    print(f"📁 输出: {workspace}")
    print("-" * 50)
    
    # Step 1: 获取视频列表
    if platform == "bilibili":
        videos_list = get_bilibili_videos(uid, cookies)
    elif platform == "youtube":
        videos_list = get_youtube_videos(uid)
    else:
        videos_list = []
    
    if not videos_list:
        print("❌ 获取视频列表失败")
        return
    
    # Step 2: 获取元数据
    videos = fetch_metadata(videos_list, platform, cookies)
    if not videos:
        print("❌ 获取元数据失败")
        return
    
    # Step 3: 分类
    videos = classify_videos(videos)
    videos.sort(key=lambda x: -x.get("view_count", 0))
    
    # Step 4: 生成输出
    generate_outputs(workspace, videos)
    
    # Step 5: 知识图谱
    if not args.skip_kg:
        build_knowledge_graph(videos, workspace)
    
    # 统计
    total_views = sum(v.get("view_count", 0) for v in videos)
    total_likes = sum(v.get("like_count", 0) for v in videos)
    cats = set()
    for v in videos:
        cats.update(v.get("categories", []))
    
    print(f"\n{'='*50}")
    print(f"✅ 完成! {workspace.name}")
    print(f"📊 {len(videos)} 个视频 | {total_views/10000:.0f}万播放 | {total_likes/10000:.0f}万点赞")
    print(f"🏷️  覆盖领域: {', '.join(sorted(cats))}")
    print(f"📁 产出目录: {workspace}/")

if __name__ == "__main__":
    main()
