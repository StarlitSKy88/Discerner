#!/usr/bin/env python3
"""
生成向量数据库 - 支持多种格式
输出: FAISS / Chroma / JSON Chunks
"""
import argparse
import json
import hashlib
import re
import os
from pathlib import Path
from datetime import datetime

WORKSPACE = Path("/Users/opc/Desktop/creator-to-agent/workspace")

def clean_text(text):
    """清理文本"""
    # 移除多余空白
    text = re.sub(r'\s+', ' ', text)
    # 移除特殊字符（保留中文、英文、数字）
    text = re.sub(r'[^\w\s\u4e00-\u9fff，。！？、：；""''（）【】《》]', '', text)
    return text.strip()

def split_into_chunks(text, max_len=500):
    """按句子拆分文本块"""
    # 句子分隔符
    sentences = re.split(r'[。！？；\n]', text)
    
    chunks = []
    current = ""
    
    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        
        if len(current) + len(sent) <= max_len:
            current += "。" + sent if current else sent
        else:
            if current:
                chunks.append(current + "。")
            current = sent
    
    if current:
        chunks.append(current + "。")
    
    return chunks

def generate_chunks_from_metadata(videos, include_title=True, include_desc=True):
    """从视频元数据生成文本块"""
    chunks = []
    
    for v in videos:
        content_parts = []
        
        if include_title:
            content_parts.append(f"视频标题：{v.get('title', '')}")
        
        if include_desc and v.get('description'):
            content_parts.append(v['description'])
        
        if v.get('tags'):
            content_parts.append(f"标签：{', '.join(v['tags'])}")
        
        # 添加播放量作为权重参考
        views = v.get('view_count', 0)
        if views > 100000:
            content_parts.append(f"🔥 高播放视频：{views:,}次播放")
        
        full_text = " | ".join(content_parts)
        full_text = clean_text(full_text)
        
        video_chunks = split_into_chunks(full_text)
        
        for chunk in video_chunks:
            chunks.append({
                "text": chunk,
                "source": v.get('bvid') or v.get('video_id'),
                "title": v.get('title', ''),
                "views": views,
                "chunk_id": hashlib.md5(chunk.encode()).hexdigest()[:8]
            })
    
    return chunks

def generate_faiss_index(chunks, output_path):
    """生成FAISS向量索引（需要faiss-cpu）"""
    try:
        import faiss
        import numpy as np
        from sentence_transformers import SentenceTransformer
        
        print("🔄 正在加载Embedding模型...")
        model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        
        print("🔄 正在生成向量...")
        texts = [c['text'] for c in chunks]
        vectors = model.encode(texts, show_progress_bar=True)
        
        # 归一化
        vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
        
        # 构建索引
        dim = vectors.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(vectors.astype('float32'))
        
        # 保存
        faiss.write_index(index, str(output_path / "index.faiss"))
        
        # 保存文本映射
        with open(output_path / "chunks.json", "w", encoding="utf-8") as f:
            json.dump(chunks, f, ensure_ascii=False, indent=2)
        
        print(f"✅ FAISS索引已保存: {output_path}/")
        return True
    except ImportError as e:
        print(f"⚠️ 缺少依赖: {e}")
        print("   安装: pip3 install faiss-cpu sentence-transformers")
        return False

def generate_chroma_db(chunks, output_path):
    """生成Chroma向量数据库"""
    try:
        import chromadb
        from sentence_transformers import SentenceTransformer
        
        print("🔄 正在加载Embedding模型...")
        model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        
        print("🔄 正在生成向量...")
        texts = [c['text'] for c in chunks]
        embeddings = model.encode(texts, show_progress_bar=True)
        
        # 创建Chroma集合
        client = chromadb.PersistentClient(path=str(output_path))
        collection = client.create_collection("knowledge_base")
        
        # 添加数据
        collection.add(
            ids=[c['chunk_id'] for c in chunks],
            embeddings=embeddings.tolist(),
            documents=[c['text'] for c in chunks],
            metadatas=[{
                "source": c['source'],
                "title": c['title'],
                "views": c['views']
            } for c in chunks]
        )
        
        print(f"✅ Chroma数据库已保存: {output_path}/")
        return True
    except ImportError as e:
        print(f"⚠️ 缺少依赖: {e}")
        print("   安装: pip3 install chromadb sentence-transformers")
        return False

def generate_json_chunks(chunks, output_path):
    """生成JSON格式的文本块（通用格式）"""
    output_file = output_path / "chunks.json"
    
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    
    # 同时生成用于LLM的上下文文件
    context_file = output_path / "context_for_llm.txt"
    with open(context_file, "w", encoding="utf-8") as f:
        f.write(f"# 知识库 - 生成于 {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"# 共 {len(chunks)} 个文本块\n\n")
        
        # 按播放量排序
        sorted_chunks = sorted(chunks, key=lambda x: -x.get('views', 0))
        
        for i, c in enumerate(sorted_chunks[:100]):  # 取Top100
            f.write(f"## [{c['source']}] {c['title']}\n")
            f.write(f"播放: {c['views']:,}\n")
            f.write(f"{c['text']}\n\n")
    
    print(f"✅ JSON chunks: {output_file}")
    print(f"✅ LLM上下文: {context_file}")
    return True

def generate_faq(chunks, output_path):
    """从内容提取FAQ（基于规则+简单推断）"""
    faqs = []
    
    # 常见的问答模式
    patterns = [
        (r"(?:怎么|如何|怎样|方法)", "方法类"),
        (r"(?:什么|哪个|哪些)", "定义类"),
        (r"(?:为什么|为何|原因)", "原因类"),
        (r"(?:免费|收费|价格|多少钱)", "价格类"),
        (r"(?:推荐|最好|最强|最棒)", "推荐类"),
    ]
    
    for c in chunks:
        text = c['text']
        for pattern, qtype in patterns:
            if re.search(pattern, text):
                # 简单处理：提取关键词作为问题
                keywords = re.findall(r'[\u4e00-\u9fa5]{2,4}', text[:100])
                if keywords:
                    question = f"{qtype}：{keywords[0]}"
                    faqs.append({
                        "question": question,
                        "answer": text[:300],
                        "source": c['source'],
                        "title": c['title']
                    })
    
    # 去重
    seen = set()
    unique_faqs = []
    for f in faqs:
        key = f['question'][:30]
        if key not in seen:
            seen.add(key)
            unique_faqs.append(f)
    
    faq_file = output_path / "faq.json"
    with open(faq_file, "w", encoding="utf-8") as f:
        json.dump(unique_faqs[:50], f, ensure_ascii=False, indent=2)
    
    print(f"✅ FAQ: {faq_file} ({len(unique_faqs)}条)")
    return True

def main():
    parser = argparse.ArgumentParser(description="生成向量数据库")
    parser.add_argument("--input", "-i", required=True, help="输入 metadata.json 路径")
    parser.add_argument("--output", "-o", default=None, help="输出目录")
    parser.add_argument("--format", "-f", choices=["json", "faiss", "chroma", "all"], 
                        default="json", help="输出格式")
    
    args = parser.parse_args()
    
    # 加载元数据
    with open(args.input, encoding="utf-8") as f:
        videos = json.load(f)
    
    print(f"📂 加载了 {len(videos)} 个视频")
    
    # 生成文本块
    print("🔄 正在分块...")
    chunks = generate_chunks_from_metadata(videos)
    print(f"📝 生成了 {len(chunks)} 个文本块")
    
    # 输出目录
    output_path = Path(args.output) if args.output else Path(args.input).parent
    output_path.mkdir(parents=True, exist_ok=True)
    
    # 按格式输出
    if args.format == "json" or args.format == "all":
        generate_json_chunks(chunks, output_path)
    
    if args.format == "faiss" or args.format == "all":
        generate_faiss_index(chunks, output_path)
    
    if args.format == "chroma" or args.format == "all":
        generate_chroma_db(chunks, output_path)
    
    # FAQ
    generate_faq(chunks, output_path)
    
    print(f"\n✅ 完成！输出目录: {output_path}/")

if __name__ == "__main__":
    main()