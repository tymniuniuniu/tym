# AI智能体开发教学项目 - 最终结课项目

## 📋 项目概述

本项目是AI智能体开发教学课程的综合实践项目，整合了所有练习模块的核心功能，实现了一个功能完整的AI智能体系统。

## 📁 项目结构

```
d:\AI\
├── final_project.py        # 最终综合项目
├── .env                    # 环境配置文件
├── env.example             # 配置模板
├── practice01/             # LLM调用基础
│   └── llm_client.py
├── practice02/             # curl网络访问
│   └── curl_client.py
├── practice03/             # 聊天记录管理
│   ├── chat_history_manager.py
│   └── chat_logger.py
├── practice04/             # AnythingLLM集成
│   └── chat_logger.py
├── practice07/             # 链式工具调用
│   └── tool_client.py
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
```

编辑 `.env` 文件，填入您的API信息：

```env
# OpenAI Compatible LLM Configuration
BASE_URL=http://127.0.0.1:1234/v1
MODEL=qwen/qwen3.5-4b
API_KEY=your_api_key_here

# AnythingLLM Configuration（可选）
ANYTHINGLLM_API_KEY=your_anythingllm_api_key
ANYTHINGLLM_WORKSPACE_SLUG=default
```

### 3. 运行最终项目

```powershell
python final_project.py
```

## 🎯 功能模块

### 1. LLM调用基础 (practice01)
- 使用Python标准库`urllib`访问OpenAI兼容API
- 统计token消耗、响应时间和token/s速度
- 支持自定义模型和API地址

### 2. curl网络访问 (practice02)
- 通过curl命令访问网页
- 支持GET/POST方法和自定义请求头
- 完善的错误处理和超时控制

### 3. 聊天记录管理 (practice03)
- **5W关键信息提取**: 每5轮聊天自动提取（Who/What/When/Where/Why）
- **日志记录**: 自动保存到 `D:\chat-log\log.txt`
- **聊天历史搜索**: 支持命令触发和自然语言触发

### 4. AnythingLLM集成 (practice04)
- 调用AnythingLLM的聊天API查询文档仓库
- 支持中文编码处理
- 使用API密钥进行认证

### 5. 链式工具调用 (practice07)
- 实现工具调用的链式执行
- 前一个工具的输出作为后一个工具的输入
- 支持最多10次迭代，防止无限循环

## 🛠️ 工具列表

| 工具名 | 功能 | 参数 |
|--------|------|------|
| web_search | 访问网页 | url, method, headers, data |
| search_files | 搜索包含关键词的文件 | directory, keyword |
| read_file | 读取文件内容 | file_path |
| write_file | 写入文件 | file_path, content |
| list_files | 列出目录文件 | directory |
| anythingllm_query | 查询文档仓库 | message |

## 📝 使用示例

### 普通聊天

```
请选择演示功能：
1. 普通聊天
2. 链式工具调用
3. 聊天历史搜索
4. 退出

输入选项 (1-4): 1
请输入消息: 你好，什么是人工智能？
回答: 人工智能（AI）是计算机科学的一个分支...
```

### 链式工具调用

```
输入选项 (1-4): 2
请输入需要链式处理的请求: 查找当前目录下所有py文件并总结内容
结果: 已找到3个文件，内容如下：...
```

### 聊天历史搜索

```
输入选项 (1-4): 3
请输入搜索关键词: 张三
搜索结果: 在聊天历史中找到张三相关内容...
```

## 🧠 核心类说明

### AIAgent 类
- 整合所有功能的核心智能体类
- 支持普通聊天、链式工具调用、历史搜索

### ChainedCallContext 类
- 链式调用上下文管理器
- 记录调用历史和中间变量
- 控制最大迭代次数

### ChatLogger 类
- 聊天记录日志管理
- 5W关键信息提取
- 历史搜索功能

## 🔧 配置说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| BASE_URL | LLM API地址 | https://api.openai.com/v1 |
| MODEL | 模型名称 | gpt-3.5-turbo |
| API_KEY | API密钥 | 空 |
| ANYTHINGLLM_API_KEY | AnythingLLM密钥 | 空 |
| ANYTHINGLLM_WORKSPACE_SLUG | 工作区标识 | default |

## 📊 技术栈

- Python 3.6+
- urllib（标准库）
- subprocess（调用curl）
- OpenAI API兼容接口
- AnythingLLM API（可选）

## 📚 课程学习路径

| 阶段 | 模块 | 学习目标 |
|------|------|----------|
| 基础 | practice01 | 掌握LLM API调用 |
| 进阶 | practice02 | 掌握网络访问能力 |
| 高级 | practice03 | 掌握对话管理和信息提取 |
| 扩展 | practice04 | 掌握外部知识库集成 |
| 综合 | practice07 | 掌握链式工具调用 |

## 🎉 项目亮点

1. **模块化设计**: 每个练习模块独立，便于学习和测试
2. **标准库优先**: 尽量使用Python标准库，减少依赖
3. **中文支持**: 完善的中文编码处理
4. **错误处理**: 完善的异常捕获和错误提示
5. **可扩展性**: 易于添加新的工具和功能

## 📝 结课总结

本项目涵盖了AI智能体开发的核心技术要点：

- ✅ LLM API调用与参数配置
- ✅ 工具调用与函数调用格式
- ✅ 聊天历史管理与压缩
- ✅ 关键信息提取（5W规则）
- ✅ 链式工具调用与上下文管理
- ✅ 外部知识库集成

通过这些实践，您已经掌握了开发一个完整AI智能体所需的核心技能！

---

**项目作者**: AI智能体开发课程  
**完成时间**: 2026年5月  
**版本**: 1.0.0
