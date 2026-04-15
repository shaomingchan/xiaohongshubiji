# 小红书笔记生成器 RedInk

> AI 驱动的小红书图文笔记创作助手，让创作从未如此简单

[![License](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-blue.svg)](https://creativecommons.org/licenses/by-nc-sa/4.0/)
[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Vue](https://img.shields.io/badge/vue-3.x-green.svg)](https://vuejs.org/)

## ✨ 功能特性

### 🎯 核心功能
- **选题灵感助手**：AI 生成 10 个爆款选题建议，支持快速选择和自由描述
- **智能大纲生成**：根据主题自动生成小红书笔记大纲（封面页 + 内容页 + 结尾页）
- **AI 图片生成**：自动为每一页生成精美配图
- **爆款文案生成**：自动生成标题、正文、标签，符合小红书爆款逻辑
- **历史记录管理**：保存所有创作记录，支持查看和重新编辑

### 🚀 高级功能
- **自动化发布**：Playwright 自动登录小红书并发布笔记（需手动登录一次）
- **自动回复评论**：AI 智能生成回复内容，自动回复笔记评论
- **图片上传支持**：支持上传参考图片，AI 根据图片生成内容
- **多服务商支持**：支持 Claude、OpenAI、Gemini、Qwen 等多个 AI 服务商

### 🎨 用户体验
- **现代化界面**：Vue 3 + TypeScript 构建的响应式 Web 界面
- **实时进度显示**：SSE 实时推送图片生成进度
- **一键打包**：支持 Windows 桌面应用打包（PyInstaller + Inno Setup）
- **系统托盘**：后台运行，随时唤起

## 🛠️ 技术栈

### 后端
- **框架**：Flask 3.0+
- **AI 服务**：Claude API、OpenAI API、Gemini API
- **图片生成**：RunningHub ComfyUI、Gemini Imagen
- **自动化**：Playwright
- **依赖管理**：uv

### 前端
- **框架**：Vue 3 + TypeScript
- **构建工具**：Vite
- **状态管理**：Pinia
- **路由**：Vue Router
- **包管理**：pnpm

## 📦 快速开始

### 环境要求
- Python 3.10+
- Node.js 18+
- pnpm 8+

### 1. 克隆项目
```bash
git clone https://github.com/shaomingchan/xiaohongshubiji.git
cd xiaohongshubiji
```

### 2. 配置后端

#### 安装依赖
```bash
cd backend
pip install uv
uv sync
```

#### 配置 API Key
复制配置文件模板：
```bash
cp text_providers.yaml.example text_providers.yaml
cp image_providers.yaml.example image_providers.yaml
```

编辑 `text_providers.yaml`，配置文本生成服务：
```yaml
active: claude  # 当前使用的服务商

providers:
  claude:
    type: openai_compatible  # 使用 OpenAI 兼容格式
    base_url: https://www.macode.cloud/v1
    api_key: your_api_key_here
    model: claude-sonnet-4-20250514
```

编辑 `image_providers.yaml`，配置图片生成服务：
```yaml
active: runninghub  # 当前使用的服务商

providers:
  runninghub:
    type: runninghub
    base_url: https://www.runninghub.cn/openapi/v2
    api_key: your_api_key_here
    workflow_id: your_workflow_id
    high_concurrency: true  # 开启高并发模式
```

#### 启动后端服务
```bash
uv run python app.py
```

后端服务将运行在 `http://localhost:12398`

### 3. 配置前端

#### 安装依赖
```bash
cd frontend
pnpm install
```

#### 启动前端服务
```bash
pnpm dev
```

前端服务将运行在 `http://localhost:5173`

### 4. 访问应用
打开浏览器访问 `http://localhost:5173`

## 🎯 使用指南

### 创作流程

#### 1. 获取选题灵感（可选）
- 点击"选题灵感"面板展开
- 选择内容领域和目标人群，或自由描述
- 选择选题风格（保守稳健/大胆创新）
- 点击"生成 10 个选题建议"
- 选择喜欢的选题，点击"使用此选题"

#### 2. 输入主题
- 在主题输入框输入你的创作主题
- 可选：上传参考图片（支持多张）
- 点击"生成大纲"

#### 3. 编辑大纲
- 查看 AI 生成的笔记大纲
- 可以编辑每一页的内容
- 点击"生成图片"

#### 4. 生成图片
- AI 自动为每一页生成配图
- 实时显示生成进度
- 失败的图片可以重新生成
- 点击"生成文案"

#### 5. 生成文案
- AI 自动生成标题、正文、标签
- 可以编辑和复制文案
- 点击"完成"保存到历史记录

### 自动化功能

#### 自动发布笔记
1. 访问"自动化"页面
2. 点击"检查登录状态"（首次需要手动登录小红书）
3. 选择要发布的历史记录
4. 点击"发布笔记"

#### 自动回复评论
1. 访问"自动化"页面
2. 点击"启动自动回复"
3. 系统每 30 分钟自动检查新评论并回复
4. 点击"停止自动回复"停止服务

## 🔧 配置说明

### 文本生成服务商

支持以下服务商：
- **Claude**：推荐使用，效果最好
- **OpenAI**：GPT-4 系列
- **Gemini**：Google Gemini Pro
- **Qwen**：阿里通义千问

配置示例（`text_providers.yaml`）：
```yaml
active: claude

providers:
  claude:
    type: openai_compatible
    base_url: https://api.anthropic.com/v1
    api_key: sk-ant-xxx
    model: claude-sonnet-4-20250514
  
  openai:
    type: openai
    base_url: https://api.openai.com/v1
    api_key: sk-xxx
    model: gpt-4-turbo-preview
```

### 图片生成服务商

支持以下服务商：
- **RunningHub**：ComfyUI 工作流，推荐使用
- **Gemini Imagen**：Google 图片生成
- **OpenAI DALL-E**：OpenAI 图片生成

配置示例（`image_providers.yaml`）：
```yaml
active: runninghub

providers:
  runninghub:
    type: runninghub
    base_url: https://www.runninghub.cn/openapi/v2
    api_key: your_api_key
    workflow_id: your_workflow_id
    high_concurrency: true
    max_concurrent: 3
```

## 📦 Windows 打包

### 构建桌面应用
```bash
# 运行一键构建脚本
build.bat
```

构建完成后，安装包位于 `dist/RedInk_Setup.exe`

### 手动构建
```bash
# 1. 构建前端
cd frontend
pnpm build

# 2. 打包后端
cd ..
pyinstaller build_windows.spec

# 3. 创建安装包
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\redink_setup.iss
```

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

### 开发流程
1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交 Pull Request

## 📄 开源协议

本项目采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 协议。

- ✅ 允许：个人使用、学习、修改、分享
- ❌ 禁止：商业使用
- 📝 要求：署名、相同方式共享

## 🙏 致谢

- 原项目：[RedInk](https://github.com/HisMax/RedInk) by 默子 (Histone)
- AI 支持：Claude Opus 4.6 (1M context)
- 图片生成：RunningHub ComfyUI

## 📮 联系方式

- GitHub：[@shaomingchan](https://github.com/shaomingchan)
- 项目地址：https://github.com/shaomingchan/xiaohongshubiji

## ⚠️ 免责声明

本项目仅供学习交流使用，请勿用于商业用途。使用自动化功能时，请遵守小红书平台规则，避免账号被封禁。

---

**让创作从未如此简单** ✨
