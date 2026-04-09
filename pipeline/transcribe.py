#!/usr/bin/env python3
"""
方向1: 内容深度挖掘
- Whisper 语音转文字
- 内容摘要生成
- 知识图谱构建
- FAQ 提取
"""
import argparse
import json
import os
import sys
import re
import hashlib
import time
from pathlib import Path
from datetime import datetime

# 外部依赖检查
def check_ffmpeg():
    import shutil
    if shutil.which("ffmpeg") or os.path.exists("/tmp/ffmpeg"):
        return True
    return False

def check_whisper():
    try:
        import whisper
        return True
    except ImportError:
        return False

def check_openai():
    try:
        import openai
        return True
    except ImportError:
        return False

# ═══════════════════════════════════════════════════════════════════
# PART 1: Whisper 转写
# ═══════════════════════════════════════════════════════════════════

def transcribe_whisper(audio_path: str, model_name: str = "tiny", 
                       output_path: str = None, lang: str = "zh") -> dict:
    """
    使用 Whisper 将音频转写为文字
    
    模型选择:
    - tiny:  ~39M params, 最快, 精度较低
    - base:  ~74M params, 快, 精度适中
    - small: ~244M params, 慢, 精度较好
    - medium:~769M params, 很慢, 精度高
    - large: ~1550M params, 最慢, 精度最高
    """
    import whisper
    
    print(f"🔄 加载 Whisper {model_name} 模型...")
    model = whisper.load_model(model_name, device="cpu")
    print("✅ 模型加载完成")
    
    print(f"🔄 转写中: {Path(audio_path).name}")
    start = time.time()
    
    result = model.transcribe(
        audio_path, 
        language=lang, 
        fp16=False,
        beam_size=5,
        best_of=5
    )
    
    elapsed = time.time() - start
    
    transcript = {
        "text": result["text"],
        "segments": [
            {
                "id": s["id"],
                "start": s["start"],
                "end": s["end"],
                "text": s["text"]
            }
            for s in result["segments"]
        ],
        "language": lang,
        "model": model_name,
        "duration_seconds": result["segments"][-1]["end"] if result["segments"] else 0,
        "word_count": len(result["text"]),
        "elapsed_seconds": elapsed
    }
    
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(transcript, f, ensure_ascii=False, indent=2)
        print(f"💾 已保存: {output_path}")
    
    return transcript

def transcribe_with_bilibili(bvid: str, cookies_path: str = None,
                              model_name: str = "tiny",
                              output_dir: str = None) -> dict:
    """
    从B站下载音频 + Whisper转写
    """
    import subprocess
    
    output_dir = Path(output_dir) if output_dir else Path(".")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    audio_file = output_dir / f"{bvid}.m4a"
    
    # 下载音频
    print(f"📥 下载音频: {bvid}")
    cmd = [
        "yt-dlp",
        "-f", "bestaudio[ext=m4a]/bestaudio",
        "--extract-audio",
        "--audio-format", "m4a",
        "--output", str(audio_file.with_suffix(".%(ext)s")),
        "--no-playlist",
        "--no-warnings",
        "--cookies", str(cookies_path) if cookies_path else None,
        f"https://www.bilibili.com/video/{bvid}"
    ]
    cmd = [c for c in cmd if c]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"⚠️ 下载失败: {result.stderr[:200]}")
        return None
    
    # 确认文件存在
    audio_files = list(output_dir.glob(f"{bvid}.*.m4a"))
    if not audio_files:
        # 尝试其他格式
        audio_files = list(output_dir.glob(f"{bvid}.*"))
    
    if not audio_files:
        print(f"⚠️ 找不到音频文件")
        return None
    
    actual_audio = audio_files[0]
    
    # 转写
    transcript_path = output_dir / f"{bvid}.transcript.json"
    return transcribe_whisper(
        str(actual_audio),
        model_name=model_name,
        output_path=str(transcript_path)
    )

# ═══════════════════════════════════════════════════════════════════
# PART 2: 内容摘要生成
# ═══════════════════════════════════════════════════════════════════

def generate_summary_with_llm(text: str, title: str = "", 
                               api_key: str = None,
                               model: str = "gpt-4o-mini") -> dict:
    """
    使用 LLM API 生成结构化摘要
    """
    try:
        from openai import OpenAI
    except ImportError:
        print("⚠️ openai 未安装，跳过LLM摘要")
        return generate_summary_rules(text, title)
    
    if not api_key:
        api_key = os.environ.get("OPENAI_API_KEY")
    
    if not api_key:
        print("⚠️ 未设置 OPENAI_API_KEY，使用规则摘要")
        return generate_summary_rules(text, title)
    
    client = OpenAI(api_key=api_key)
    
    prompt = f"""你是一个视频内容分析师。请分析以下视频内容，生成结构化摘要。

视频标题: {title}

内容文本（前2000字）:
{text[:2000]}

请生成以下格式的摘要（JSON）：
{{
    "核心观点": "1-2句话总结视频主要观点",
    "关键知识点": ["知识点1", "知识点2", "知识点3"],
    "实用技巧": ["技巧1", "技巧2"],
    "目标受众": "适合什么人群观看",
    "推荐指数": "1-5星",
    "一句话推荐": "一句话推荐这个视频"
}}

只输出JSON，不要其他文字。"""

    print("🔄 调用 LLM 生成摘要...")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "你是一个专业的视频内容分析助手。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3,
        max_tokens=500
    )
    
    import json as json_mod
    try:
        summary = json_mod.loads(response.choices[0].message.content)
        return summary
    except:
        return {"error": "解析失败", "raw": response.choices[0].message.content}

def generate_summary_rules(text: str, title: str = "") -> dict:
    """
    基于规则生成摘要（无需LLM API）
    """
    # 提取高频词
    words = re.findall(r'[\w]{2,4}', text)
    from collections import Counter
    word_freq = Counter(words)
    
    # 提取关键句子（包含数字/对比/推荐等）
    key_patterns = [
        r'[\d]+[万分个]+',
        r'免费|付费|便宜|推荐',
        r'最[好强棒新]',
        r'技巧|方法|秘诀'
    ]
    
    key_sentences = []
    for para in text[:2000].split('。'):
        for pattern in key_patterns:
            if re.search(pattern, para):
                key_sentences.append(para.strip()[:100])
                break
    
    return {
        "核心观点": f"基于《{title}》内容分析",
        "关键知识点": [f"文本共{len(text)}字", "包含视频内容要点"],
        "实用技巧": key_sentences[:3] if key_sentences else ["详细内容请观看原视频"],
        "目标受众": "AI工具爱好者",
        "推荐指数": "4星",
        "一句话推荐": f"《{title}》值得观看",
        "method": "rules"
    }

def summarize_transcripts(transcripts_dir: str, output_path: str = None) -> list:
    """
    批量生成摘要
    """
    transcripts_dir = Path(transcripts_dir)
    summaries = []
    
    for transcript_file in transcripts_dir.glob("*.transcript.json"):
        print(f"\n📝 摘要: {transcript_file.name}")
        
        with open(transcript_file, encoding="utf-8") as f:
            data = json.load(f)
        
        summary = generate_summary_with_llm(
            text=data["text"],
            title=transcript_file.stem
        )
        
        summaries.append({
            "video_id": transcript_file.stem.replace(".transcript", ""),
            "transcript_path": str(transcript_file),
            "summary": summary,
            "word_count": data["word_count"]
        })
    
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(summaries, f, ensure_ascii=False, indent=2)
        print(f"\n💾 摘要已保存: {output_path}")
    
    return summaries

# ═══════════════════════════════════════════════════════════════════
# PART 3: 知识图谱构建
# ═══════════════════════════════════════════════════════════════════

def extract_knowledge_graph(metadata_path: str, transcripts_dir: str = None) -> dict:
    """
    从元数据和转写文本构建知识图谱
    """
    with open(metadata_path, encoding="utf-8") as f:
        videos = json.load(f)
    
    # 工具库（从视频标签和描述中提取）
    tools = {}
    categories = {
        "AI对话": ["豆包", "DeepSeek", "ChatGPT", "Claude", "Kimi", "文心", "通义", "Gemini", "Grok"],
        "AI编程": ["Cursor", "Claude Code", "Copilot", "Ollama", "API", "RAG", "Huggingface"],
        "AI创作": ["Nano Banana", "Flux", "Midjourney", "Veo", "Runway", "AI生图", "AI视频"],
        "Agent": ["Agent", "MCP", "n8n", "智能体", "工作流", "自动化"],
        "AI热点": ["GPT", "o1", "R1", "诺贝尔", "AI春晚"]
    }
    
    # 统计每个工具的出现频率
    for video in videos:
        text = video.get("title", "") + video.get("description", "") + " ".join(video.get("tags", []))
        
        for cat, keywords in categories.items():
            for tool in keywords:
                if tool in text:
                    if tool not in tools:
                        tools[tool] = {"count": 0, "category": cat, "videos": []}
                    tools[tool]["count"] += 1
                    tools[tool]["videos"].append({
                        "bvid": video.get("bvid"),
                        "title": video.get("title")
                    })
    
    # 排序
    sorted_tools = sorted(tools.items(), key=lambda x: -x[1]["count"])
    
    # 构建节点和边
    nodes = []
    edges = []
    
    for tool, info in sorted_tools:
        nodes.append({
            "id": tool,
            "label": tool,
            "category": info["category"],
            "count": info["count"],
            "videos": info["videos"][:3]  # 最多3个关联视频
        })
    
    # 同一类别的工具建立关联
    cat_groups = {}
    for tool, info in tools.items():
        cat = info["category"]
        if cat not in cat_groups:
            cat_groups[cat] = []
        cat_groups[cat].append(tool)
    
    for cat, group in cat_groups.items():
        for i, t1 in enumerate(group):
            for t2 in group[i+1:]:
                edges.append({
                    "source": t1,
                    "target": t2,
                    "relation": "同领域"
                })
    
    graph = {
        "nodes": nodes,
        "edges": edges,
        "stats": {
            "total_tools": len(tools),
            "total_videos": len(videos),
            "categories": list(cat_groups.keys())
        },
        "top_tools": sorted_tools[:20]
    }
    
    return graph

def export_knowledge_graph_json(graph: dict, output_path: str):
    """导出为 JSON """
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    print(f"💾 知识图谱已保存: {output_path}")

def export_knowledge_graph_markdown(graph: dict, output_path: str):
    """导出为 Markdown 格式（便于阅读）"""
    lines = ["# 知识图谱\n"]
    lines.append(f"## 统计\n")
    lines.append(f"- 工具总数: {graph['stats']['total_tools']}")
    lines.append(f"- 视频总数: {graph['stats']['total_videos']}")
    lines.append(f"- 类别: {', '.join(graph['stats']['categories'])}\n")
    
    for cat in graph["stats"]["categories"]:
        cat_nodes = [n for n in graph["nodes"] if n["category"] == cat]
        cat_nodes.sort(key=lambda x: -x["count"])
        lines.append(f"## {cat}\n")
        for node in cat_nodes[:10]:
            lines.append(f"- **{node['label']}** ({node['count']}次)")
            for v in node["videos"][:2]:
                lines.append(f"  - [{v['title']}](https://bilibili.com/video/{v['bvid']})")
        lines.append("")
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"💾 Markdown知识图谱已保存: {output_path}")

# ═══════════════════════════════════════════════════════════════════
# PART 4: FAQ 提取
# ═══════════════════════════════════════════════════════════════════

def extract_faq_from_transcripts(transcripts_dir: str, output_path: str = None) -> list:
    """
    从转写文本中提取 FAQ
    """
    import re
    from pathlib import Path
    
    faqs = []
    
    # 问题模式
    question_patterns = [
        r'(?:怎么|如何|怎样|方法)[，,](.+?)[。.]',
        r'(?:什么|哪个|哪些|哪个)[？?](.+?)[。.]',
        r'(?:为什么|为何|原因)[，,](.+?)[。.]',
        r'大家可能[不太]?(?:知道|了解|熟悉)[的是](.+?)[。.]',
        r'举个例子[来说]?(?:我们)?(.+?)[。.]',
    ]
    
    # 关键词提取模式
    key_phrases = [
        r'推荐[的是]?\S+',
        r'S?最[好强棒新]\S+',
        r'\S+技巧',
        r'\S+免费',
        r'\S+付费',
        r'\S+神器',
        r'\S+教程',
    ]
    
    for transcript_file in Path(transcripts_dir).glob("*.transcript.json"):
        with open(transcript_file, encoding="utf-8") as f:
            data = json.load(f)
        
        text = data["text"]
        bvid = transcript_file.stem.replace(".transcript", "")
        
        # 提取问答对
        for pattern in question_patterns:
            matches = re.finditer(pattern, text)
            for m in matches:
                answer_start = m.end()
                answer_text = text[answer_start:answer_start+200]
                if len(answer_text) > 20:
                    faqs.append({
                        "question": m.group(0)[:50],
                        "answer": answer_text.strip()[:200],
                        "source": bvid,
                        "type": "inferred"
                    })
        
        # 提取关键知识点
        for pattern in key_phrases:
            matches = re.findall(pattern, text)
            for match in matches:
                if len(match) > 3 and len(match) < 20:
                    faqs.append({
                        "question": f"关于{match}的讲解",
                        "answer": f"秋芝在视频中详细介绍了{match}的使用方法和技巧",
                        "source": bvid,
                        "type": "topic"
                    })
    
    # 去重
    seen = set()
    unique_faqs = []
    for f in faqs:
        key = f["question"][:30]
        if key not in seen and len(f["answer"]) > 20:
            seen.add(key)
            unique_faqs.append(f)
    
    unique_faqs = unique_faqs[:100]  # 限制数量
    
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(unique_faqs, f, ensure_ascii=False, indent=2)
        print(f"💾 FAQ已保存: {output_path} ({len(unique_faqs)}条)")
    
    return unique_faqs

# ═══════════════════════════════════════════════════════════════════
# 主程序
# ═══════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="内容深度挖掘 - Whisper转写/摘要/知识图谱")
    subparsers = parser.add_subparsers(dest="command", help="子命令")
    
    # transcribe 子命令
    transcribe_parser = subparsers.add_parser("transcribe", help="转写音频")
    transcribe_parser.add_argument("--audio", help="音频文件路径")
    transcribe_parser.add_argument("--bvid", help="B站视频BV号（自动下载+转写）")
    transcribe_parser.add_argument("--cookies", help="B站Cookie文件")
    transcribe_parser.add_argument("--model", default="tiny", 
                                   choices=["tiny","base","small","medium","large"],
                                   help="Whisper模型大小")
    transcribe_parser.add_argument("--lang", default="zh", help="语言")
    transcribe_parser.add_argument("--output", "-o", help="输出路径")
    
    # summarize 子命令
    summarize_parser = subparsers.add_parser("summarize", help="生成摘要")
    summarize_parser.add_argument("--transcripts", required=True, help="转写文件目录")
    summarize_parser.add_argument("--output", "-o", help="输出路径")
    summarize_parser.add_argument("--api-key", help="OpenAI API Key")
    
    # graph 子命令
    graph_parser = subparsers.add_parser("graph", help="构建知识图谱")
    graph_parser.add_argument("--metadata", required=True, help="metadata.json路径")
    graph_parser.add_argument("--transcripts", help="转写文件目录（可选）")
    graph_parser.add_argument("--output-dir", "-o", help="输出目录")
    
    # faq 子命令
    faq_parser = subparsers.add_parser("faq", help="提取FAQ")
    faq_parser.add_argument("--transcripts", required=True, help="转写文件目录")
    faq_parser.add_argument("--output", "-o", help="输出路径")
    
    # all 子命令
    all_parser = subparsers.add_parser("all", help="运行全部")
    all_parser.add_argument("--workspace", required=True, help="工作空间路径")
    all_parser.add_argument("--cookies", help="B站Cookie文件")
    all_parser.add_argument("--api-key", help="OpenAI API Key")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    print("=" * 50)
    print(f"🚀 内容深度挖掘 - {args.command}")
    print("=" * 50)
    
    # 依赖检查
    print(f"📦 ffmpeg: {'✅' if check_ffmpeg() else '❌'}")
    print(f"📦 whisper: {'✅' if check_whisper() else '❌'}")
    print(f"📦 openai: {'✅' if check_openai() else '❌'}")
    
    if args.command == "transcribe":
        if args.audio:
            result = transcribe_whisper(args.audio, args.model, args.output, args.lang)
            print(f"\n✅ 转写完成: {result['word_count']}字, {result['duration_seconds']:.0f}秒")
        elif args.bvid:
            cookies = args.cookies or str(Path(__file__).parent.parent / "config" / "bilibili_cookies.txt")
            if not Path(cookies).exists():
                print("⚠️ Cookie文件不存在，将尝试无Cookie下载")
                cookies = None
            result = transcribe_with_bilibili(args.bvid, cookies, args.model)
            if result:
                print(f"\n✅ 转写完成: {result['word_count']}字")
    
    elif args.command == "summarize":
        results = summarize_transcripts(args.transcripts, args.output)
        print(f"\n✅ 生成了 {len(results)} 个摘要")
    
    elif args.command == "graph":
        output_dir = Path(args.output_dir) if args.output_dir else Path(args.metadata).parent
        output_dir.mkdir(parents=True, exist_ok=True)
        graph = extract_knowledge_graph(args.metadata, args.transcripts)
        export_knowledge_graph_json(graph, output_dir / "knowledge-graph.json")
        export_knowledge_graph_markdown(graph, output_dir / "knowledge-graph.md")
        print(f"\n✅ 知识图谱构建完成: {graph['stats']['total_tools']}个工具节点")
    
    elif args.command == "faq":
        faqs = extract_faq_from_transcripts(args.transcripts, args.output)
        print(f"\n✅ 提取了 {len(faqs)} 条FAQ")
    
    elif args.command == "all":
        workspace = Path(args.workspace)
        metadata_path = workspace / "metadata.json"
        
        if not metadata_path.exists():
            print(f"❌ 找不到 metadata.json: {metadata_path}")
            return
        
        # 1. 知识图谱
        print("\n📊 Step 1: 构建知识图谱...")
        graph_dir = workspace / "knowledge-graph"
        graph_dir.mkdir(exist_ok=True)
        graph = extract_knowledge_graph(str(metadata_path))
        export_knowledge_graph_json(graph, graph_dir / "knowledge-graph.json")
        export_knowledge_graph_markdown(graph, graph_dir / "knowledge-graph.md")
        
        # 2. FAQ
        print("\n📝 Step 2: 提取FAQ...")
        transcript_dir = workspace / "transcripts"
        if transcript_dir.exists() and any(transcript_dir.glob("*.json")):
            faqs = extract_faq_from_transcripts(str(transcript_dir), transcript_dir / "faq.json")
        
        print("\n✅ 全部完成！")

if __name__ == "__main__":
    main()
