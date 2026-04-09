#!/usr/bin/env python3
"""
方向4: 自动化增强
- 增量同步（只抓新视频）
- 定时更新（Cron）
- Diff 更新（只更新变化部分）
"""
import argparse
import json
import hashlib
import subprocess
import time
from pathlib import Path
from datetime import datetime
import os

WORKSPACE = Path("/Users/opc/Desktop/creator-to-agent/workspace")
STATE_FILE = WORKSPACE / ".sync_state.json"

def load_state():
    """加载同步状态"""
    if STATE_FILE.exists():
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_state(state):
    """保存同步状态"""
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def get_file_hash(path):
    """计算文件MD5"""
    if not Path(path).exists():
        return None
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()

def incremental_sync(creator_name: str, uid: str = None, cookies_path: str = None) -> dict:
    """
    增量同步：只抓取新视频，不重复下载已有
    """
    creator_dir = WORKSPACE / creator_name
    metadata_path = creator_dir / "metadata.json"
    
    # 加载旧数据
    old_videos = {}
    if metadata_path.exists():
        with open(metadata_path, encoding="utf-8") as f:
            old_data = json.load(f)
            for v in old_data:
                old_videos[v.get("bvid")] = v
    
    print(f"📂 已有 {len(old_videos)} 个视频记录")
    
    # 获取新列表
    print(f"🔄 获取最新视频列表...")
    bv_ids = get_bilibili_list(uid or creator_name)
    
    new_bv_ids = [b for b in bv_ids if b not in old_videos]
    print(f"🆕 发现 {len(new_bv_ids)} 个新视频")
    
    if not new_bv_ids:
        print("✅ 没有新视频，同步完成")
        return {"new": 0, "updated": 0, "unchanged": len(old_videos)}
    
    # 获取新视频元数据
    print(f"📊 获取 {len(new_bv_ids)} 个新视频的元数据...")
    new_videos = fetch_metadata_batch(new_bv_ids, cookies_path)
    
    # 合并
    all_videos = list(old_videos.values()) + new_videos
    all_videos.sort(key=lambda x: -(x.get("view_count") or 0))
    
    # 保存
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(all_videos, f, ensure_ascii=False, indent=2)
    
    # 更新 video-index
    index_path = creator_dir / "video-index.json"
    if index_path.exists():
        generate_video_index(all_videos, index_path)
    
    # 更新状态
    state = load_state()
    state[creator_name] = {
        "last_sync": datetime.now().isoformat(),
        "total_videos": len(all_videos),
        "new_videos": len(new_videos),
        "metadata_hash": get_file_hash(metadata_path)
    }
    save_state(state)
    
    print(f"✅ 同步完成: {len(new_videos)} 个新视频, 共 {len(all_videos)} 个")
    return {"new": len(new_videos), "total": len(all_videos)}

def diff_update(creator_name: str, cookies_path: str = None) -> dict:
    """
    Diff更新：检测元数据变化，只更新变化的部分
    """
    creator_dir = WORKSPACE / creator_name
    metadata_path = creator_dir / "metadata.json"
    
    if not metadata_path.exists():
        print("❌ metadata.json 不存在，先运行完整抓取")
        return None
    
    with open(metadata_path, encoding="utf-8") as f:
        old_data = json.load(f)
    
    old_by_bvid = {v["bvid"]: v for v in old_data}
    
    print(f"🔄 检查 {len(old_by_bvid)} 个视频的更新...")
    
    updated = []
    unchanged = []
    
    for bvid in list(old_by_bvid.keys())[:20]:  # 限制每次检查数量
        new_meta = fetch_single_metadata(bvid, cookies_path)
        if new_meta:
            old_meta = old_by_bvid[bvid]
            if (new_meta.get("view_count", 0) != old_meta.get("view_count", 0) or
                new_meta.get("like_count", 0) != old_meta.get("like_count", 0)):
                updated.append(new_meta)
            else:
                unchanged.append(bvid)
        time.sleep(0.5)  # 避免请求过快
    
    # 更新数据
    for u in updated:
        old_by_bvid[u["bvid"]] = u
    
    all_videos = list(old_by_bvid.values())
    all_videos.sort(key=lambda x: -(x.get("view_count") or 0))
    
    # 保存
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(all_videos, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Diff完成: {len(updated)} 个更新, {len(unchanged)} 个未变")
    return {"updated": len(updated), "unchanged": len(unchanged)}

def setup_cron(creator_name: str, schedule: str = "daily") -> str:
    """
    设置定时任务（自动注册到OpenClaw Cron）
    """
    workspace = WORKSPACE / creator_name
    
    # 创建定时任务脚本
    cron_script = WORKSPACE / f"cron_{creator_name}.sh"
    with open(cron_script, "w") as f:
        f.write(f"""#!/bin/bash
# 自动同步 {creator_name} 的视频数据
cd {WORKSPACE}
python3 pipeline/auto_sync.py sync "{creator_name}"
python3 pipeline/generate_agent.py --workspace "{workspace}" 2>/dev/null
echo "[$(date)] {creator_name} 同步完成"
""")
    os.chmod(cron_script, 0o755)
    
    # 解析调度时间
    schedule_map = {
        "hourly": "0 * * * *",
        "daily": "0 9 * * *",
        "weekly": "0 9 * * 0"
    }
    cron_expr = schedule_map.get(schedule, schedule)
    
    return f"""# {creator_name} 定时同步
{cron_expr} {cron_script}
"""

def sync_status():
    """查看同步状态"""
    state = load_state()
    if not state:
        print("📭 暂无同步记录")
        return
    
    print("📊 同步状态:")
    for creator, info in state.items():
        print(f"  {creator}:")
        print(f"    上次同步: {info.get('last_sync', 'N/A')}")
        print(f"    视频总数: {info.get('total_videos', 0)}")
        print(f"    新增视频: {info.get('new_videos', 0)}")

# ─── 辅助函数 ─────────────────────────────────────

def get_bilibili_list(uid: str) -> list:
    """获取B站视频列表"""
    cmd = [
        "yt-dlp", "--flat-playlist", "--print", "%(id)s",
        f"https://space.bilibili.com/{uid}/upload/video"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return [line.strip() for line in result.stdout.split("\n") if line.strip().startswith("BV")]

def fetch_metadata_batch(bv_ids: list, cookies_path: str = None) -> list:
    """批量获取元数据"""
    videos = []
    for i, bvid in enumerate(bv_ids):
        if (i+1) % 10 == 0:
            print(f"  进度: {i+1}/{len(bv_ids)}")
        meta = fetch_single_metadata(bvid, cookies_path)
        if meta:
            videos.append(meta)
        time.sleep(0.3)
    return videos

def fetch_single_metadata(bvid: str, cookies_path: str = None) -> dict:
    """获取单个视频元数据"""
    cmd = [
        "yt-dlp", "--no-warnings", "--no-playlist",
        "--print", "%(title)s|%(view_count)s|%(like_count)s|%(duration)s|%(description)s|%(tags)s",
        f"https://www.bilibili.com/video/{bvid}"
    ]
    if cookies_path and Path(cookies_path).exists():
        cmd.extend(["--cookies", str(cookies_path)])
    
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        return None
    
    parts = result.stdout.strip().split("|")
    if len(parts) < 2:
        return None
    
    return {
        "bvid": bvid,
        "title": parts[0] if len(parts) > 0 else "",
        "view_count": int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0,
        "like_count": int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0,
        "duration": parts[3] if len(parts) > 3 else "",
        "description": parts[4][:500] if len(parts) > 4 else "",
        "tags": parts[5].split(",") if len(parts) > 5 else [],
        "url": f"https://www.bilibili.com/video/{bvid}/",
        "fetched_at": datetime.now().isoformat()
    }

def generate_video_index(videos: list, output_path: Path):
    """生成带分类的视频索引"""
    ai_tools = ["豆包","DeepSeek","ChatGPT","Claude","Kimi","GPT","Gemini","Grok"]
    ai_code = ["Cursor","Claude Code","Ollama","API","RAG","编程","Huggingface"]
    ai_imgvid = ["Nano Banana","Flux","Veo","AI视频","AI生图","Midjourney"]
    ai_agent = ["Agent","MCP","n8n","智能体","工作流"]
    
    entries = []
    for v in videos:
        cats = []
        combined = v.get("title","") + v.get("description","") + " ".join(v.get("tags",[]))
        if any(k in combined for k in ai_tools): cats.append("AI工具")
        if any(k in combined for k in ai_code): cats.append("AI编程")
        if any(k in combined for k in ai_imgvid): cats.append("AI创作")
        if any(k in combined for k in ai_agent): cats.append("Agent")
        if not cats: cats = ["AI工具"]
        
        entries.append({
            "bvid": v["bvid"],
            "title": v["title"],
            "views": v.get("view_count", 0),
            "likes": v.get("like_count", 0),
            "categories": cats,
            "tags": v.get("tags", []),
            "url": v.get("url", f"https://www.bilibili.com/video/{v['bvid']}/")
        })
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)

# ─── 主程序 ─────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="自动化同步工具")
    subparsers = parser.add_subparsers(dest="cmd")
    
    # sync 子命令
    sync_parser = subparsers.add_parser("sync", help="增量同步")
    sync_parser.add_argument("creator", help="创作者目录名")
    sync_parser.add_argument("--uid", help="B站UID")
    sync_parser.add_argument("--cookies", help="Cookie文件")
    
    # diff 子命令
    diff_parser = subparsers.add_parser("diff", help="Diff更新")
    diff_parser.add_argument("creator", help="创作者目录名")
    diff_parser.add_argument("--cookies", help="Cookie文件")
    
    # cron 子命令
    cron_parser = subparsers.add_parser("cron", help="设置定时任务")
    cron_parser.add_argument("creator", help="创作者目录名")
    cron_parser.add_argument("--schedule", default="daily",
                            choices=["hourly","daily","weekly"])
    
    # status 子命令
    subparsers.add_parser("status", help="查看同步状态")
    
    args = parser.parse_args()
    
    if not args.cmd:
        parser.print_help()
        return
    
    print("=" * 50)
    if args.cmd == "sync":
        print(f"🔄 增量同步: {args.creator}")
        print("=" * 50)
        incremental_sync(args.creator, args.uid, args.cookies)
    
    elif args.cmd == "diff":
        print(f"🔄 Diff更新: {args.creator}")
        print("=" * 50)
        diff_update(args.creator, args.cookies)
    
    elif args.cmd == "cron":
        print(f"⏰ 设置定时任务: {args.creator}")
        cron_entry = setup_cron(args.creator, args.schedule)
        print(f"\n📋 Cron表达式:")
        print(cron_entry)
        
        # 保存crontab
        cron_file = WORKSPACE / f"{args.creator}.cron"
        with open(cron_file, "w") as f:
            f.write(cron_entry)
        print(f"\n💾 已保存到: {cron_file}")
    
    elif args.cmd == "status":
        sync_status()

if __name__ == "__main__":
    main()
