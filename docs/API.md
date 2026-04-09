# API Reference

## 核心模块

### creator_to_agent (creator-to-agent.py)

#### `detect_platform(url: str) -> tuple[str, str]`

检测URL所属平台和ID。

```python
from creator_to_agent import detect_platform

platform, uid = detect_platform("https://space.bilibili.com/385670211")
# platform: "bilibili", uid: "385670211"
```

#### `get_bilibili_videos(uid: str, cookies: Path = None) -> list[str]`

获取B站UP主的所有视频BV号。

```python
from pathlib import Path
from creator_to_agent import get_bilibili_videos

bv_ids = get_bilibili_videos("385670211", Path("config/cookies.txt"))
# ['BV1WxXZBKE4A', 'BV1xxx', ...]
```

#### `get_youtube_videos(channel: str) -> list[str]`

获取YouTube频道的所有视频ID。

```python
from creator_to_agent import get_youtube_videos

video_ids = get_youtube_videos("TechChannel")
# ['dQw4w9WgXcQ', ...]
```

#### `fetch_metadata(videos: list[str], platform: str, cookies: Path = None) -> list[dict]`

批量获取视频元数据。

```python
from creator_to_agent import fetch_metadata

videos = fetch_metadata(
    ["BV1WxXZBKE4A", "BV1xxx"],
    platform="bilibili",
    cookies=Path("config/cookies.txt")
)
# [{'title': '...', 'view_count': 10000, ...}, ...]
```

---

### pipeline.transcribe

#### `transcribe_whisper(audio_path: str, model_name: str = "tiny", lang: str = "zh") -> dict`

使用Whisper转写音频。

```python
from pipeline.transcribe import transcribe_whisper

result = transcribe_whisper(
    audio_path="path/to/audio.m4a",
    model_name="tiny",
    lang="zh"
)
# {'text': '...', 'segments': [...], 'word_count': 1000}
```

#### `extract_knowledge_graph(metadata_path: str) -> dict`

从元数据构建知识图谱。

```python
from pipeline.transcribe import extract_knowledge_graph

graph = extract_knowledge_graph("workspace/xxx/metadata.json")
# {'nodes': [...], 'edges': [...], 'stats': {...}}
```

---

### pipeline.generate_vector_db

#### `generate_json_chunks(chunks: list, output_path: Path)`

生成JSON格式的文本块。

```python
from pathlib import Path
from pipeline.generate_vector_db import generate_json_chunks

generate_json_chunks(
    chunks=[{'text': '...', 'source': 'xxx'}],
    output_path=Path("output/")
)
```

---

### pipeline.auto_sync

#### `incremental_sync(creator_name: str, uid: str = None, cookies_path: str = None) -> dict`

增量同步创作者视频。

```python
from pipeline.auto_sync import incremental_sync

result = incremental_sync("秋芝2046", "385670211")
# {'new': 5, 'total': 91}
```

---

## CLI 命令

### 主入口

```bash
# 抓取创作者
python3 creator-to-agent.py "https://space.bilibili.com/385670211"

# 查看已收录
python3 creator-to-agent.py list

# 增量同步
python3 creator-to-agent.py sync 秋芝2046

# 构建知识图谱
python3 creator-to-agent.py kg 秋芝2046
```

### 子模块

```bash
# 转写音频
python3 pipeline/transcribe.py transcribe --audio path/to/audio.m4a

# 构建知识图谱
python3 pipeline/transcribe.py graph --metadata workspace/xxx/metadata.json

# 生成向量库
python3 pipeline/generate_vector_db.py --input workspace/xxx/metadata.json --format json
```

---

## 数据结构

### metadata.json

```json
[
  {
    "platform": "bilibili",
    "vid": "BV1WxXZBKE4A",
    "title": "视频标题",
    "view_count": 100000,
    "like_count": 5000,
    "duration": "10:30",
    "description": "视频描述",
    "tags": ["标签1", "标签2"],
    "upload_date": "2024-01-01",
    "url": "https://www.bilibili.com/video/BV1WxXZBKE4A/",
    "fetched_at": "2024-01-01T00:00:00"
  }
]
```

### knowledge-graph.json

```json
{
  "nodes": [
    {"id": "ChatGPT", "label": "ChatGPT", "category": "AI对话", "count": 18}
  ],
  "edges": [
    {"source": "ChatGPT", "target": "GPT", "relation": "同领域"}
  ],
  "stats": {
    "total_tools": 31,
    "total_videos": 86,
    "categories": ["AI对话", "AI编程", "AI创作"]
  }
}
```