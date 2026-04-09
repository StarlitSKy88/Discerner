# Creator-to-Agent 使用指南

> 把任意创作者内容 → 变成你的专属AI助手

## 一、概述

本工具可以从B站、YouTube等平台抓取创作者的视频内容，自动生成：

| 产出物 | 用途 |
|--------|------|
| `metadata.json` | 原始视频数据（标题、播放量、标签等） |
| `video-index.json` | 结构化视频索引 |
| `SKILL.md` | OpenClaw/Claude 可用的Skill文档 |
| `knowledge-graph.json` | 工具/概念知识图谱 |
| `vector-db/chunks.json` | RAG向量检索文本块 |
| `faq.json` | 常见问题提取 |

---

## 二、环境准备

### 1. 依赖安装

```bash
# 基础依赖
pip3 install yt-dlp openai

# 可选：Whisper 转写（需要 ffmpeg）
pip3 install openai-whisper pydub soundfile

# 可选：向量数据库
pip3 install faiss-cpu sentence-transformers chromadb
```

### 2. FFmpeg 安装（Whisper转写需要）

```bash
# 方法A: 下载静态编译版本
curl -sL "https://evermeet.cx/ffmpeg/getrelease/ffmpeg/zip" -o /tmp/ffmpeg.zip
unzip -o /tmp/ffmpeg.zip -d /tmp/
chmod +x /tmp/ffmpeg

# 方法B: Homebrew (macOS)
brew install ffmpeg

# 验证
/tmp/ffmpeg -version
```

---

## 三、快速开始

### 查看已收录创作者

```bash
cd ~/Desktop/creator-to-agent
python3 creator-to-agent.py list
```

### 抓取新创作者（B站）

```bash
python3 creator-to-agent.py "https://space.bilibili.com/385670211"
```

**B站需要Cookie**（因为有反爬）：

1. 登录B站网页版
2. 按F12打开开发者工具 → Application → Cookies
3. 导出 SESSDATA、bili_jct、DedeUserID
4. 保存到 `config/bilibili_cookies.txt`，格式：

```
# Netscape HTTP Cookie File
.bilibili.com	TRUE	/	TRUE	1735689600	SESSDATA=你的SESSDATA值
.bilibili.com	TRUE	/	TRUE	1735689600	bili_jct=你的bili_jct值
.bilibili.com	TRUE	/	TRUE	1735689600	DedeUserID=你的DedeUserID值
```

### 抓取新创作者（YouTube）

```bash
# 方式1: 频道主页
python3 creator-to-agent.py "https://www.youtube.com/@频道名"

# 方式2: 指定输出目录名
python3 creator-to-agent.py "https://www.youtube.com/@频道名" -n 我的自定义目录
```

**YouTube不需要Cookie**，开箱即用。

---

## 四、日常使用

### 增量同步（只抓新视频）

```bash
# 同步指定创作者
python3 creator-to-agent.py sync 秋芝2046
python3 creator-to-agent.py sync 我的自定义目录
```

### 构建/更新知识图谱

```bash
python3 creator-to-agent.py kg 秋芝2046
```

### 设置定时自动同步

```bash
# 每天早上9点自动同步
python3 creator-to-agent.py setup-cron 秋芝2046 --schedule daily
```

---

## 五、高级功能

### 使用 Whisper 转写音频

```bash
# 转写单个视频
python3 pipeline/transcribe.py transcribe --bvid BV1WxXZBKE4A --cookies config/bilibili_cookies.txt

# 批量转写（需要先下载音频）
python3 pipeline/transcribe.py transcribe --audio /path/to/audio.m4a

# 模型选择（默认tiny）
# tiny | base | small | medium | large
python3 pipeline/transcribe.py transcribe --audio /path/to/audio.m4a --model base
```

### 生成向量数据库（RAG）

```bash
# 生成 JSON 格式 chunks（轻量，推荐）
python3 pipeline/generate_vector_db.py --input workspace/创作者名/metadata.json --format json

# 生成完整向量库（需要更多依赖）
python3 pipeline/generate_vector_db.py --input workspace/创作者名/metadata.json --format all
```

### 批量下载字幕/音频

```bash
# 批量下载字幕
python3 scripts/batch_download.py --bvid-list "BV1xxx,BV2xxx" --cookies config/bilibili_cookies.txt

# 批量获取元数据
python3 scripts/fetch_metadata.py --input video_ids.txt --cookies config/bilibili_cookies.txt
```

---

## 六、与 OpenClaw/Claude 集成

### 方式1: 手动复制 SKILL.md

```bash
# 将生成的 SKILL.md 复制到 OpenClaw skills 目录
cp workspace/秋芝2046/SKILL.md ~/.qclaw/skills/qiuzhi2046/SKILL.md
```

### 方式2: 自动生成完整 Agent

```bash
# 生成完整 Agent 包
python3 pipeline/generate_agent.py --creator "秋芝2046" --output ~/.qclaw/skills/
```

### 在对话中使用

对话时直接提问即可：

```
用户：推荐一个免费的AI编程工具
AI (秋芝Skill)：根据视频内容，推荐...
```

---

## 七、故障排除

### B站返回 412 错误

- **原因**：IP被临时风控
- **解决**：提供有效的Cookie，或等待几小时后重试

### B站返回 -403/-509 错误

- **原因**：Cookie过期或权限不足
- **解决**：重新登录B站并导出新的Cookie

### yt-dlp 找不到视频

- **原因**：视频已被删除或设为私有
- **解决**：检查URL是否正确

### Whisper 转写失败

- **原因**：缺少 ffmpeg
- **解决**：参考上面的 FFmpeg 安装步骤

### 下载速度慢

- **原因**：B站/YouTube 限速
- **解决**：
  - 使用代理
  - 降低并发数（修改脚本中的 sleep 时间）

---

## 八、目录结构

```
creator-to-agent/
├── creator-to-agent.py     # ⭐ 主入口（一键工具）
├── pipeline/
│   ├── auto_sync.py        # 增量同步 / Cron
│   ├── transcribe.py       # Whisper 转写 / 知识图谱
│   ├── generate_vector_db.py  # 向量数据库生成
│   ├── generate_agent.py  # Agent 包生成
│   └── fetch_multi_platform.py # 多平台抓取
├── scripts/
│   ├── batch_download.py   # 批量下载字幕
│   ├── fetch_metadata.py   # 批量获取元数据
│   └── read_safari_cookies.py # Safari Cookie 读取
├── config/
│   └── bilibili_cookies.txt # B站 Cookie
├── workspace/              # ⭐ 产出目录
│   └── 秋芝2046/
│       ├── metadata.json
│       ├── video-index.json
│       ├── SKILL.md
│       ├── knowledge-graph/
│       └── vector-db/
└── README.md
```

---

## 九、常见问题

**Q: 支持哪些平台？**

A: B站（需要Cookie）、YouTube（不需要Cookie）。小红书、知乎等平台框架已搭建，需要额外配置。

**Q: 抓取多少视频有上限？**

A: 默认抓取前200个视频。可以在 `creator-to-agent.py` 中修改 `--playlist-items` 参数。

**Q: 如何更新已有创作者的最新视频？**

A: 使用 `python3 creator-to-agent.py sync 创作者名`，会增量抓取新视频。

**Q: 生成的 Skill 可以直接用吗？**

A: 可以。将 `SKILL.md` 复制到 OpenClaw 的 skills 目录即可使用。

---

## 十、示例：添加新创作者完整流程

```bash
# 1. 打开工具目录
cd ~/Desktop/creator-to-agent

# 2. 查看命令帮助
python3 creator-to-agent.py -h

# 3. 抓取B站创作者
python3 creator-to-agent.py "https://space.bilibili.com/12345678"

# 4. 查看生成的文件
ls -la workspace/bilibili_12345678/

# 5. 查看知识图谱
cat workspace/bilibili_12345678/knowledge-graph/knowledge-graph.md

# 6. 设置每日自动同步
python3 creator-to-agent.py setup-cron bilibili_12345678 --schedule daily

# 7. 复制为 OpenClaw Skill
mkdir -p ~/.qclaw/skills/新创作者名
cp workspace/bilibili_12345678/SKILL.md ~/.qclaw/skills/新创作者名/
```

---

**完成！** 现在你可以用这个工具抓取任意创作者的内容了。

遇到问题随时问我！
