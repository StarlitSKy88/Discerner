#!/usr/bin/env python3
"""
内容分析 + Skill 生成脚本
读取 transcripts/ 目录下的所有字幕，用 AI 提炼后生成 Skills
"""

import os
import json
import sys
from pathlib import Path
from datetime import datetime

WORKSPACE = Path(__file__).parent.parent / "workspace"


def read_all_transcripts(creator_name: str) -> dict:
    """读取所有字幕文件"""
    transcripts_dir = WORKSPACE / creator_name / "transcripts"
    if not transcripts_dir.exists():
        print(f"[!] 找不到字幕目录: {transcripts_dir}")
        return {}

    results = {}
    total_chars = 0
    for bv_dir in sorted(transcripts_dir.iterdir()):
        if not bv_dir.is_dir():
            continue
        # 找字幕文件
        for sub_file in bv_dir.glob("*.vtt"):
            content = sub_file.read_text(encoding="utf-8")
            # 简单清理 VTT 格式
            lines = []
            for line in content.split("\n"):
                line = line.strip()
                if line and not line.startswith(("WEBVTT", "NOTE", "STYLE", "WEBVTT")):
                    # 移除时间戳行
                    if "-->" not in line and not line.replace(":", "").replace(".", "").isdigit():
                        lines.append(line)
            clean_text = " ".join(lines)
            results[bv_dir.name] = {
                "text": clean_text[:5000],  # 限制长度
                "file": str(sub_file),
                "chars": len(clean_text)
            }
            total_chars += len(clean_text)

    print(f"[+] 读取了 {len(results)} 个字幕文件，共 {total_chars} 字")
    return results


def generate_analysis_prompt(creator_name: str, transcripts: dict) -> str:
    """生成 AI 分析 prompt（用于粘贴到 AI 对话中分析）"""
    prompt = f"""## 任务：分析博主「{creator_name}」的所有内容，提炼核心知识体系

### 博主简介（请根据内容自己推断）

### 一、视频列表与内容概览
"""
    for bv, info in transcripts.items():
        preview = info["text"][:200].replace("\n", " ")
        prompt += f"- **{bv}**：{preview}...\n"

    prompt += f"""
### 二、分析要求

请深度阅读以上内容后，输出以下内容：

#### 1. 博主定位
- 主要内容方向：
- 目标受众：
- 核心价值：

#### 2. 主题域聚类（识别 3-8 个核心主题）
每个主题包含：
- 主题名称
- 涵盖的视频/BV号
- 核心观点（3-5条）

#### 3. 方法论提炼
针对每个主题，提炼出：
- 框架/模型名称
- 核心步骤
- 适用场景
- 注意事项

#### 4. 高频金句
列出博主最常说的 10 句话（可作为 Agent 风格参考）

#### 5. Skill 列表建议
基于内容分析，建议生成哪些专用 Skills（3-5个）：
1. Skill名称：
   - 触发场景：
   - 核心功能：

#### 6. 回答风格特征
- 语言风格：
- 常用口头禅：
- 思维习惯：

请尽可能详细，这将直接影响生成的 Skill 质量。
"""
    return prompt


def save_analysis(creator_name: str, analysis: str):
    """保存分析结果"""
    output_dir = WORKSPACE / creator_name / "summaries"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "analysis.md"
    output_path.write_text(analysis, encoding="utf-8")
    print(f"[+] 分析结果已保存: {output_path}")
    return str(output_path)


def main():
    if len(sys.argv) < 2:
        print("用法: python3 analyze.py <博主名>")
        sys.exit(1)

    creator_name = sys.argv[1]
    print(f"📊 开始分析博主：{creator_name}")

    # 读取字幕
    transcripts = read_all_transcripts(creator_name)
    if not transcripts:
        print("[!] 没有找到字幕文件，请先运行 pipeline.py 抓取内容")
        sys.exit(1)

    # 生成分析 prompt
    prompt = generate_analysis_prompt(creator_name, transcripts)
    print(f"\n[=] 分析 Prompt 已生成（{len(prompt)} 字）")
    print(f"    请将以下内容复制给 AI 进行分析：\n")
    print("─" * 60)
    print(prompt[:2000] + "...（内容较长，已截断）")
    print("─" * 60)

    # 也可以保存完整 prompt
    prompt_path = WORKSPACE / creator_name / "summaries" / "analysis_prompt.md"
    prompt_path.parent.mkdir(parents=True, exist_ok=True)
    prompt_path.write_text(prompt, encoding="utf-8")
    print(f"\n[+] 完整 prompt 已保存: {prompt_path}")
    print(f"    把这个文件的内容发给我，我来帮你分析！")


if __name__ == "__main__":
    main()
