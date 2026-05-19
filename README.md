# AI智能体开发教学项目

这是一个基于Python的AI智能体开发教学项目，包含多个实践练习模块。

## 📁 项目结构

```
d:\AI\
├── .env                    # 环境配置文件（需手动创建）
├── .gitignore              # Git排除规则
├── env.example             # 配置模板
├── practice01/             # LLM调用基础
│   └── llm_client.py
├── practice02/             # curl网络访问
│   └── curl_client.py
├── practice03/             # 聊天记录管理
│   ├── chat_history_manager.py
│   └── chat_logger.py      # 5W关键信息提取和搜索
├── practice04/             # AnythingLLM集成
│   └── chat_logger.py      # 包含anythingllm_query功能
├── tool_chat_client.py     # 工具聊天客户端（集成所有工具）
├── venv/                   # Python虚拟环境
└── README.md               # 项目文档
```

## 🚀 快速开始

### 1. 激活虚拟环境

```powershell
.\venv\Scripts\activate
```

### 2. 配置环境变量

```powershell
copy env.example .env
# 编辑.env文件，填入您的API信息
```

### 3. 运行练习

```powershell
# Practice 01: LLM调用
python practice01/llm_client.py

# Practice 02: curl网络访问
python practice02/curl_client.py

# Practice 03: 聊天记录总结压缩
python practice03/chat_history_manager.py

# Practice 03: 5W关键信息提取和搜索
python practice03/chat_logger.py

# Practice 04: AnythingLLM查询测试
python practice04/chat_logger.py

# 工具聊天客户端（集成所有功能）
python tool_chat_client.py
```

## 📚 练习模块

### Practice 01: LLM调用基础
- 使用Python标准库`urllib`访问OpenAI兼容API
- 统计token消耗、时间和token/s速度
- 支持自定义模型和API地址

### Practice 02: curl网络访问
- 通过curl命令访问网页
- 支持GET/POST方法和自定义请求头
- 错误处理和超时控制

### Practice 03: 聊天记录管理

#### chat_history_manager.py
- 自动检测聊天轮数和上下文长度
- 超过5轮或3000字符时触发总结
- 前70%内容压缩总结，后30%保留原文
- 使用LLM自动生成对话摘要

#### chat_logger.py
- **5W关键信息提取**: 每5轮聊天自动提取关键信息（Who/What/When/Where/Why）
- **日志记录**: 自动保存到 `D:\chat-log\log.txt`，支持增量更新
- **聊天历史搜索**: 支持 `/search` 命令或关键词触发搜索
- **智能触发**: 识别"查找聊天历史"等自然语言指令

### Practice 04: AnythingLLM集成

#### chat_logger.py
- **anythingllm_query**: 调用AnythingLLM的聊天API查询文档仓库
- 使用curl命令访问 `http://localhost:3001/api/v1/workspace/{workspace_slug}/chat`
- 支持中文编码处理
- 使用API密钥进行认证

## 🔧 配置说明

在`.env`文件中配置以下参数：

```
# OpenAI Compatible LLM Configuration
BASE_URL=http://127.0.0.1:1234/v1
MODEL=qwen/qwen3.5-4b
API_KEY=your_api_key_here

# AnythingLLM Configuration
ANYTHINGLLM_API_KEY=your_anythingllm_api_key_here
ANYTHINGLLM_WORKSPACE_SLUG=default
```

## 📝 功能特性

| 功能 | 说明 |
|------|------|
| LLM调用 | 支持OpenAI兼容协议 |
| 网络访问 | 通过curl命令访问网页 |
| 历史压缩 | 自动总结压缩聊天记录 |
| 5W提取 | 每5轮提取关键信息（Who/What/When/Where/Why） |
| 日志记录 | 自动保存到 `D:\chat-log\log.txt` |
| 历史搜索 | 支持命令触发和自然语言触发 |
| 文档仓库查询 | 通过AnythingLLM查询知识库 |
| 性能统计 | 统计token消耗和响应速度 |

## 🎯 使用方法

### 聊天历史搜索

**命令触发**
```
/search 关键词
/search 张三的学习计划
```

**自然语言触发**
```
查找聊天历史
搜索聊天记录
查看历史
之前聊的内容是什么？
```

### 文档仓库查询

当用户提到以下关键词时，自动触发AnythingLLM查询：
- 文档仓库
- 文件仓库
- 仓库
- 知识库
- 文档库
- 资料库

**示例**
```
文档仓库里有什么内容？
请查询文件仓库中的项目文档
仓库里的API文档在哪里？
```

## 🛠️ 技术栈

- Python 3.6+
- urllib（标准库）
- subprocess（调用curl）
- OpenAI API兼容接口
- AnythingLLM API

## 🔗 AnythingLLM配置

确保AnythingLLM服务已启动：
- 默认地址: `http://localhost:3001`
- API文档: `http://localhost:3001/api/docs/`
- 需要配置API密钥和工作区slug
