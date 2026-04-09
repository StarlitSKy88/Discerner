#!/usr/bin/env python3
"""批量获取秋芝2046所有视频的元数据（标题、简介、标签）"""
import subprocess, json, time, sys
from pathlib import Path

COOKIE = "/Users/opc/Desktop/creator-to-agent/config/bilibili_cookies.txt"
YTDLP  = "/Users/opc/Library/Python/3.9/bin/yt-dlp"
OUT    = Path("/Users/opc/Desktop/creator-to-agent/workspace/秋芝2046/metadata.json")

# 从 yt-dlp flat-playlist 拿到的 86 个 BV 号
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

def fetch_one(bvid):
    """用 yt-dlp --dump-json 拿单个视频元数据"""
    url = f"https://www.bilibili.com/video/{bvid}"
    cmd = [YTDLP, "--cookies", COOKIE, "--dump-json", "--no-playlist", "--no-warnings", url]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if r.returncode == 0 and r.stdout.strip():
            d = json.loads(r.stdout.strip())
            return {
                "bvid": bvid,
                "title": d.get("title", ""),
                "description": d.get("description", ""),
                "tags": d.get("tags", []),
                "uploader": d.get("uploader", ""),
                "uploader_id": d.get("uploader_id", ""),
                "view_count": d.get("view_count", 0),
                "like_count": d.get("like_count", 0),
                "comment_count": d.get("comment_count", 0),
                "duration": d.get("duration", 0),
                "timestamp": d.get("timestamp", 0),
                "upload_date": d.get("upload_date", ""),
                "webpage_url": d.get("webpage_url", ""),
            }
    except Exception as e:
        pass
    return {"bvid": bvid, "title": "", "error": str(e)}

def main():
    all_data = []
    total = len(BVIDS)
    print(f"🎬 获取 {total} 个视频元数据\n")

    for i, bvid in enumerate(BVIDS, 1):
        print(f"[{i}/{total}] {bvid} ...", end=" ", flush=True)
        d = fetch_one(bvid)
        title = d.get("title", "?") or d.get("error", "?")
        print(f"✓ {title[:40]}" if d.get("title") else f"✗ {d.get('error','err')[:30]}")
        all_data.append(d)
        if i < total:
            time.sleep(1.5)  # 礼貌限速

    # 保存
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    ok = sum(1 for d in all_data if d.get("title"))
    print(f"\n✅ 完成: {ok}/{total} 个有标题")
    print(f"💾 保存到: {OUT}")

    # 内容分析
    print("\n📊 内容概览:")
    all_tags = {}
    for d in all_data:
        for t in d.get("tags", []):
            all_tags[t] = all_tags.get(t, 0) + 1
    top_tags = sorted(all_tags.items(), key=lambda x: -x[1])[:15]
    for tag, cnt in top_tags:
        print(f"  #{tag} ({cnt}次)")

    total_views = sum(d.get("view_count", 0) for d in all_data)
    total_likes = sum(d.get("like_count", 0) for d in all_data)
    print(f"\n总播放: {total_views:,} | 总点赞: {total_likes:,}")

if __name__ == "__main__":
    main()
