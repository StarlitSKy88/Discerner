# Creator-to-Agent

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/yourusername/creator-to-agent.svg)](https://github.com/yourusername/creator-to-agent/stargazers)

**把任意创作者内容 → 变成你的专属AI助手**

从B站、YouTube等平台抓取创作者视频，自动生成可交互的AI Skill/Agent

</div>

---

## ✨ 特性

- 🤖 **一键抓取** - 只需提供创作者主页URL，自动获取全部视频元数据
- 🧠 **知识图谱** - 自动构建工具/概念关联图谱
- 📝 **向量检索** - 生成RAG文本块，支持语义搜索
- 🔄 **增量同步** - 自动追踪创作者最新内容
- 🌐 **多平台支持** - B站、YouTube（更多平台开发中）
- 🔌 **OpenClaw/Claude集成** - 直接生成可用的Skill/Agent

---

## 📦 安装

```bash
# 克隆项目
git clone https://github.com/yourusername/creator-to-agent.git
cd creator-to-agent

# 创建虚拟环境（推荐）
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# 安装依赖
pip3 install -r requirements.txt
```

### requirements.txt

```
yt-dlp>=2024.1.0
openai>=1.0.0
requests>=2.31.0
```

### 可选依赖

```bash
# Whisper 语音转写（需要 ffmpeg）
pip3 install openai-whisper pydub soundfile

# 向量数据库
pip3 install faiss-cpu sentence-transformers chromadb
```

---

## 🚀 快速开始

### 1. 查看已收录创作者

```bash
python3 creator-to-agent.py list
```

### 2. 抓取新创作者

**B站**（需要Cookie）:
```bash
# 方式1: 命令行参数
python3 creator-to-agent.py "https://space.bilibili.com/385670211" --cookies config/my_cookies.txt

# 方式2: 保存Cookie文件
# 将Cookie保存到 config/bilibili_cookies.txt
python3 creator-to-agent.py "https://space.bilibili.com/385670211"
```

**YouTube**（无需Cookie）:
```bash
python3 creator-to-agent.py "https://www.youtube.com/@频道名"
```

### 3. 增量同步

```bash
python3 creator-to-agent.py sync 秋芝2046
```

### 4. 集成到 OpenClaw

```bash
# 复制为Skill
mkdir -p ~/.qclaw/skills/新技能名
cp workspace/创作者名/SKILL.md ~/.qclaw/skills/新技能名/

# 重启OpenClaw
openclaw gateway restart
```

---

## 📖 文档

- [完整使用指南](README.md)
- [故障排除](docs/TROUBLESHOOTING.md)
- [API参考](docs/API.md)
- [贡献指南](CONTRIBUTING.md)

---

## 🗂️ 项目结构

```
creator-to-agent/
├── creator-to-agent.py     # 主入口（一键工具）
├── pipeline/
│   ├── auto_sync.py        # 增量同步 / Cron
│   ├── transcribe.py       # Whisper 转写 / 知识图谱
│   ├── generate_vector_db.py  # 向量数据库
│   └── generate_agent.py  # Agent 包生成
├── scripts/
│   ├── batch_download.py   # 批量下载
│   └── fetch_metadata.py   # 批量元数据
├── config/                 # 配置文件
├── workspace/              # 产出目录
├── docs/                   # 文档
├── tests/                  # 测试
└── requirements.txt        # 依赖
```

---

## 🔧 配置

### B站 Cookie 获取

1. 登录 [B站](https://www.bilibili.com)
2. F12 → Application → Cookies → bilibili.com
3. 导出 SESSDATA、bili_jct、DedeUserID
4. 保存到 `config/bilibili_cookies.txt`:

```
# Netscape HTTP Cookie File
.bilibili.com	TRUE	/	TRUE	1735689600	SESSDATA=xxx
.bilibili.com	TRUE	/	TRUE	1735689600	bili_jct=xxx
.bilibili.com	TRUE	/	TRUE	1735689600	DedeUserID=xxx
```

---

## 🤝 贡献

欢迎提交 Issue 和 PR！

1. Fork 本项目
2. 创建分支 (`git checkout -b feature/新功能`)
3. 提交更改 (`git commit -m 'Add some feature'`)
4. 推送分支 (`git push origin feature/新功能`)
5. 提交 PR

---

## 📝 License

MIT License - see [LICENSE](LICENSE)

---

## 🙏 致谢

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - 强大的视频下载工具
- [Whisper](https://github.com/openai/whisper) - 语音识别
- [OpenClaw](https://github.com/...) - Agent 平台