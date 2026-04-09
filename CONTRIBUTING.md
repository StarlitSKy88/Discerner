# 贡献指南

欢迎贡献 Creator-to-Agent！

## 如何贡献

### 1. 报告问题

发现Bug或有新功能建议？请提交 [Issue](https://github.com/yourusername/creator-to-agent/issues)。

请包含：
- 清晰的标题和描述
- 复现步骤
- 环境信息（Python版本、操作系统等）
- 错误日志（如适用）

### 2. 提交代码

1. Fork 本项目
2. 克隆到本地：
   ```bash
   git clone https://github.com/yourusername/creator-to-agent.git
   cd creator-to-agent
   ```
3. 创建功能分支：
   ```bash
   git checkout -b feature/新功能
   ```
4. 进行开发，确保代码风格一致
5. 编写测试（如果适用）
6. 提交更改：
   ```bash
   git add .
   git commit -m 'Add: 新功能描述'
   ```
7. 推送到你的仓库：
   ```bash
   git push origin feature/新功能
   ```
8. 提交 Pull Request

### 3. 代码规范

- 使用 Python 3.9+
- 遵循 [PEP 8](https://peps.python.org/pep-0008/)
- 使用类型注解（推荐）
- 保持函数简洁（建议 < 50 行）
- 添加合理的注释和文档字符串

### 4. 提交信息格式

推荐使用 [Conventional Commits](https://www.conventionalcommits.org/)：

```
<type>(<scope>): <description>

[可选的正文]

[可选的脚注]
```

类型：
- `feat`: 新功能
- `fix`: Bug修复
- `docs`: 文档更新
- `refactor`: 代码重构
- `test`: 测试相关
- `chore`: 其他更改

示例：
```
feat(platform): 添加小红书平台支持

fix(transcribe): 修复ffmpeg路径检测问题
```

---

## 开发环境设置

```bash
# 克隆项目
git clone https://github.com/yourusername/creator-to-agent.git
cd creator-to-agent

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装开发依赖
pip3 install -r requirements.txt
pip3 install pytest black flake8 mypy

# 运行测试
python3 -m pytest tests/

# 代码格式化
black .

# 类型检查
mypy .
```

---

## 项目结构

```
creator-to-agent/
├── creator-to-agent.py     # 主入口
├── pipeline/               # 核心处理模块
├── scripts/                # 工具脚本
├── tests/                  # 测试
├── docs/                   # 文档
└── workspace/              # 用户数据（不提交）
```

---

## 建议贡献方向

- 🔴 **高优先**：新平台支持（抖音、快手、B站、小红书）
- 🟠 **中优先**：性能优化、错误处理增强
- 🟡 **低优先**：新功能探索（视频理解、多模态）

---

感谢你的贡献！ 🎉