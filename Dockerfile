# ============================================================
# Creator-to-Agent Docker Image
# ============================================================
# 构建: docker build -t creator-to-agent .
# 运行: docker run --rm -it -v $(pwd)/workspace:/app/workspace creator-to-agent --help
# ============================================================

FROM python:3.10-slim

LABEL maintainer="yourname@example.com"
LABEL description="把任意创作者内容变成你的专属AI助手"

# 安装系统依赖（ffmpeg 用于 Whisper 音频处理）
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# 设置工作目录
WORKDIR /app

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 安装可选依赖（Whisper + 向量库）
RUN pip install --no-cache-dir openai-whisper pydub soundfile \
    faiss-cpu sentence-transformers chromadb

# 复制项目代码
COPY . .

# 创建输出目录
RUN mkdir -p /app/workspace

# 默认命令
CMD ["python", "creator-to-agent.py", "--help"]

# ============================================================
# 使用示例
# ============================================================
# 
# 1. 快速开始（抓取B站创作者）
#    docker run --rm -it \
#      -v $(pwd)/workspace:/app/workspace \
#      -v /path/to/cookies.txt:/app/config/bilibili_cookies.txt:ro \
#      creator-to-agent \
#      "https://space.bilibili.com/385670211"
#
# 2. YouTube（无需Cookie）
#    docker run --rm -it \
#      -v $(pwd)/workspace:/app/workspace \
#      creator-to-agent \
#      "https://www.youtube.com/@频道名"
#
# 3. 交互模式
#    docker run --rm -it \
#      -v $(pwd)/workspace:/app/workspace \
#      -v /path/to/cookies.txt:/app/config/bilibili_cookies.txt:ro \
#      --entrypoint python \
#      creator-to-agent \
#      creator-to-agent.py list
# ============================================================
