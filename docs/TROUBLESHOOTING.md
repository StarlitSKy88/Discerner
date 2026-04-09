# 故障排除指南

## 常见问题

### 1. B站返回 412 错误

**错误信息**: `HTTP Error 412: Precondition Failed`

**原因**: IP被B站临时风控

**解决方案**:

```bash
# 方法1: 使用有效Cookie
python3 creator-to-agent.py "https://space.bilibili.com/xxx" --cookies config/cookies.txt

# 方法2: 等待1小时后重试

# 方法3: 使用代理
export HTTP_PROXY="http://127.0.0.1:7890"
export HTTPS_PROXY="http://127.0.0.1:7890"
python3 creator-to-agent.py "https://space.bilibili.com/xxx"
```

---

### 2. B站返回 -403/-509 错误

**错误信息**: `bili api response: -403` 或 `-509`

**原因**: Cookie过期或权限不足

**解决方案**:

1. 重新登录B站
2. 获取新的Cookie（参考安装指南）
3. 更新 `config/bilibili_cookies.txt`

---

### 3. YouTube 下载失败

**错误信息**: `Unable to extract video data` 或 `Video unavailable`

**可能原因**:
- 视频被删除或设为私有
- 视频地区限制
- 网络问题

**解决方案**:

```bash
# 检查URL是否正确
# 尝试添加代理
export HTTPS_PROXY="http://127.0.0.1:7890"
python3 creator-to-agent.py "https://www.youtube.com/watch?v=xxx"
```

---

### 4. Whisper 转写失败

**错误信息**: `FileNotFoundError: ffmpeg not found`

**原因**: 未安装 FFmpeg

**解决方案**:

```bash
# macOS
brew install ffmpeg

# 或下载静态编译版本
curl -sL "https://evermeet.cx/ffmpeg/getrelease/ffmpeg/zip" -o /tmp/ffmpeg.zip
unzip -o /tmp/ffmpeg.zip -d /tmp/
export PATH="/tmp:$PATH"
```

---

### 5. 下载速度极慢

**原因**: B站/YouTube 限速

**解决方案**:

```bash
# 1. 使用代理
export HTTPS_PROXY="http://127.0.0.1:7890"

# 2. 修改脚本中的请求间隔（pipeline/transcribe.py）
time.sleep(1)  # 改为更长的间隔
```

---

### 6. 内存不足错误

**错误信息**: `MemoryError` 或 `Killed`

**原因**: 处理大量视频时内存不足

**解决方案**:

```bash
# 1. 分批处理
python3 scripts/fetch_metadata.py --input video_ids.txt --batch-size 20

# 2. 使用更小的Whisper模型
python3 pipeline/transcribe.py transcribe --audio xxx.m4a --model tiny

# 3. 关闭其他应用程序释放内存
```

---

### 7. UnicodeDecodeError

**错误信息**: `UnicodeDecodeError: 'utf-8' codec...`

**原因**: 文件编码问题

**解决方案**:

```python
# 在读取文件时指定编码
with open(file, 'r', encoding='utf-8') as f:
    # 或
with open(file, 'r', encoding='gbk') as f:
```

---

### 8. ModuleNotFoundError

**错误信息**: `ModuleNotFoundError: No module named 'xxx'`

**原因**: 缺少Python模块

**解决方案**:

```bash
# 安装缺失的模块
pip3 install yt-dlp openai requests

# 或安装全部依赖
pip3 install -r requirements.txt
```

---

## 性能优化

### 加速下载

1. 使用代理
2. 增加并发数（在脚本中修改）
3. 避开高峰期（凌晨）

### 减少资源占用

1. 使用 `tiny` 模型进行Whisper转写
2. 分批处理视频
3. 定期清理缓存

---

## 获取帮助

1. 查看 [README.md](README.md)
2. 搜索 [GitHub Issues](https://github.com/yourusername/creator-to-agent/issues)
3. 提交新的 Issue