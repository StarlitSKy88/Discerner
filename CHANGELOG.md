# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project structure
- B站视频抓取功能
- YouTube视频抓取功能
- 元数据解析 (标题、播放量、标签等)
- 知识图谱自动构建
- 向量文本块生成
- 增量同步功能
- Whisper语音转写支持
- OpenClaw Skill生成
- 多平台框架（预留小红书、知乎等）
- Cron定时任务支持
- FAQ自动提取

### Known Issues
- 小红书、知乎平台需要额外登录配置
- 部分视频字幕获取依赖平台AI字幕
- 向量数据库功能需要更多测试

---

## [0.1.0] - 2026-04-09

### Added
- 首个可用版本
- 成功抓取秋芝2046的86个视频
- 生成完整的Skill/Agent包