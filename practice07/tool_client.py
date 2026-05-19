import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from practice01.llm_client import load_env, call_llm
from practice02.curl_client import curl_request


class ChainedCallContext:
    def __init__(self, max_iterations=10):
        self.max_iterations = max_iterations
        self.current_iteration = 0
        self.call_history = []
        self.variables = {}
        self.final_answer = None
    
    def add_call(self, tool_name, arguments, result):
        self.call_history.append({
            "iteration": self.current_iteration,
            "tool_name": tool_name,
            "arguments": arguments,
            "result": result,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        })
    
    def set_variable(self, name, value):
        self.variables[name] = value
    
    def get_variable(self, name, default=None):
        return self.variables.get(name, default)
    
    def increment_iteration(self):
        self.current_iteration += 1
    
    def is_max_iterations_reached(self):
        return self.current_iteration >= self.max_iterations
    
    def get_history_summary(self):
        summary = []
        for call in self.call_history:
            result_preview = str(call['result'])[:100] + "..." if len(str(call['result'])) > 100 else str(call['result'])
            summary.append(f"步骤{call['iteration']}: 调用 {call['tool_name']}，参数={call['arguments']}，结果={result_preview}")
        return "\n".join(summary)
    
    def get_variables_summary(self):
        return ", ".join([f"{k}={v}" for k, v in self.variables.items()])


class ToolChatClient:
    def __init__(self):
        self.env_vars = load_env()
        self.tools = {
            "web_search": {
                "name": "web_search",
                "description": "使用curl访问网页并返回内容",
                "parameters": {
                    "url": {
                        "type": "string",
                        "description": "要访问的网页URL",
                        "required": True
                    },
                    "method": {
                        "type": "string",
                        "description": "HTTP方法，默认为GET",
                        "required": False
                    },
                    "headers": {
                        "type": "object",
                        "description": "HTTP请求头",
                        "required": False
                    },
                    "data": {
                        "type": "string",
                        "description": "POST请求数据",
                        "required": False
                    }
                }
            },
            "search_files": {
                "name": "search_files",
                "description": "在指定目录下搜索包含关键词的文件",
                "parameters": {
                    "directory": {
                        "type": "string",
                        "description": "搜索目录路径",
                        "required": True
                    },
                    "keyword": {
                        "type": "string",
                        "description": "搜索关键词",
                        "required": True
                    }
                }
            },
            "read_file": {
                "name": "read_file",
                "description": "读取指定文件的内容",
                "parameters": {
                    "file_path": {
                        "type": "string",
                        "description": "文件路径",
                        "required": True
                    }
                }
            },
            "write_file": {
                "name": "write_file",
                "description": "将内容写入指定文件",
                "parameters": {
                    "file_path": {
                        "type": "string",
                        "description": "文件路径",
                        "required": True
                    },
                    "content": {
                        "type": "string",
                        "description": "要写入的内容",
                        "required": True
                    }
                }
            },
            "list_files": {
                "name": "list_files",
                "description": "列出指定目录下的所有文件",
                "parameters": {
                    "directory": {
                        "type": "string",
                        "description": "目录路径",
                        "required": True
                    }
                }
            }
        }
        
        self.system_prompt = """
你是一个智能工具调用助手，能够进行链式工具调用。前一个工具的输出可以作为后一个工具的输入参数。

可用工具列表：
1. web_search(url, method, headers, data): 使用curl访问网页并返回内容
2. search_files(directory, keyword): 在指定目录下搜索包含关键词的文件
3. read_file(file_path): 读取指定文件的内容
4. write_file(file_path, content): 将内容写入指定文件
5. list_files(directory): 列出指定目录下的所有文件

链式调用规则：
- 你可以根据前一个工具的输出结果决定下一步调用哪个工具
- 使用上下文变量存储中间结果，格式为 {{variable_name}}
- 例如：先用 search_files 找到文件，再用 read_file 读取内容，最后用 write_file 保存结果

决策流程：
1. 分析用户请求，决定是否需要调用工具
2. 如果需要调用工具，选择合适的工具和参数
3. 执行工具后，根据结果决定下一步操作
4. 如果任务完成，直接给出最终回答

请按照以下JSON格式输出你的决策：

完成任务时：
{"done": true, "answer": "最终回答内容"}

继续调用工具时：
{"done": false, "tool_call": {"name": "工具名称", "arguments": {"参数名": "参数值"}}}

示例：
用户请求："查找当前目录下所有py文件并总结内容"
第一步：{"done": false, "tool_call": {"name": "search_files", "arguments": {"directory": ".", "keyword": ".py"}}}
第二步（基于搜索结果）：{"done": false, "tool_call": {"name": "read_file", "arguments": {"file_path": "example.py"}}}
最后：{"done": true, "answer": "找到的文件内容总结如下：..."}\
        """.strip()
    
    def get_tool_list(self):
        return self.tools
    
    def get_system_prompt(self):
        return self.system_prompt
    
    def call_tool(self, tool_name, **kwargs):
        if tool_name not in self.tools:
            return {"status": "error", "message": f"Unknown tool: {tool_name}"}
        
        if tool_name == "web_search":
            url = kwargs.get("url")
            if not url:
                return {"status": "error", "message": "url is required"}
            
            method = kwargs.get("method", "GET")
            headers = kwargs.get("headers", {})
            data = kwargs.get("data", None)
            
            return curl_request(url, method=method, headers=headers, data=data)
        
        elif tool_name == "search_files":
            directory = kwargs.get("directory")
            keyword = kwargs.get("keyword")
            
            if not directory:
                return {"status": "error", "message": "directory is required"}
            if not keyword:
                return {"status": "error", "message": "keyword is required"}
            
            try:
                matches = []
                for root, dirs, files in os.walk(directory):
                    for file in files:
                        if keyword in file:
                            matches.append(os.path.join(root, file))
                return {"status": "success", "content": matches, "message": f"找到 {len(matches)} 个文件"}
            except Exception as e:
                return {"status": "error", "message": str(e)}
        
        elif tool_name == "read_file":
            file_path = kwargs.get("file_path")
            if not file_path:
                return {"status": "error", "message": "file_path is required"}
            
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                return {"status": "success", "content": content}
            except Exception as e:
                return {"status": "error", "message": str(e)}
        
        elif tool_name == "write_file":
            file_path = kwargs.get("file_path")
            content = kwargs.get("content")
            
            if not file_path:
                return {"status": "error", "message": "file_path is required"}
            if content is None:
                return {"status": "error", "message": "content is required"}
            
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(content)
                return {"status": "success", "message": f"文件写入成功: {file_path}"}
            except Exception as e:
                return {"status": "error", "message": str(e)}
        
        elif tool_name == "list_files":
            directory = kwargs.get("directory")
            if not directory:
                return {"status": "error", "message": "directory is required"}
            
            try:
                files = [f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))]
                dirs = [d for d in os.listdir(directory) if os.path.isdir(os.path.join(directory, d))]
                return {"status": "success", "files": files, "directories": dirs}
            except Exception as e:
                return {"status": "error", "message": str(e)}
        
        return {"status": "error", "message": f"Tool {tool_name} not implemented"}


def extract_json_from_response(response_text):
    if not response_text:
        return None
    
    match = re.search(r'```json\s*([\s\S]*?)\s*```', response_text)
    if match:
        return match.group(1)
    
    match = re.search(r'```\s*([\s\S]*?)\s*```', response_text)
    if match:
        return match.group(1)
    
    return response_text


def parse_llm_response(response_text):
    try:
        json_text = extract_json_from_response(response_text)
        if not json_text:
            return None
        
        parsed = json.loads(json_text)
        return parsed
    except json.JSONDecodeError:
        return None
    except Exception:
        return None


def build_analysis_prompt(user_request, context):
    history_summary = context.get_history_summary()
    variables_summary = context.get_variables_summary()
    
    prompt = f"""
用户请求：{user_request}

已执行的步骤：
{history_summary if history_summary else "无"}

当前上下文变量：
{variables_summary if variables_summary else "无"}

请分析当前状态并决定下一步操作：

可用工具：
1. web_search(url, method, headers, data): 使用curl访问网页并返回内容
2. search_files(directory, keyword): 在指定目录下搜索包含关键词的文件
3. read_file(file_path): 读取指定文件的内容
4. write_file(file_path, content): 将内容写入指定文件
5. list_files(directory): 列出指定目录下的所有文件

决策规则：
- 如果任务已完成，直接给出最终回答
- 如果需要继续调用工具，请选择合适的工具和参数
- 可以使用前一步的结果作为当前步骤的参数

请按照JSON格式输出决策：
完成任务：{{"done": true, "answer": "最终回答"}}
继续调用：{{"done": false, "tool_call": {{"name": "工具名", "arguments": {{"参数": "值"}}}}}}
    """.strip()
    
    return prompt


def execute_chained_tool_call(client, user_request, max_iterations=10):
    context = ChainedCallContext(max_iterations=max_iterations)
    
    print(f"开始链式工具调用，用户请求：{user_request}")
    print("=" * 60)
    
    while not context.is_max_iterations_reached():
        context.increment_iteration()
        print(f"\n第 {context.current_iteration} 轮迭代")
        
        prompt = build_analysis_prompt(user_request, context)
        
        base_url = client.env_vars.get("BASE_URL", "https://api.openai.com/v1")
        model = client.env_vars.get("MODEL", "gpt-3.5-turbo")
        api_key = client.env_vars.get("API_KEY", "")
        
        if not api_key:
            print("Error: API_KEY not found in .env file")
            return {"status": "error", "message": "API_KEY not configured"}
        
        try:
            response = call_llm(base_url, model, api_key, prompt)
            llm_response = response["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"LLM调用失败: {e}")
            return {"status": "error", "message": f"LLM调用失败: {e}"}
        
        print(f"LLM响应: {llm_response[:200]}..." if len(llm_response) > 200 else f"LLM响应: {llm_response}")
        
        parsed_response = parse_llm_response(llm_response)
        
        if not parsed_response:
            print("无法解析LLM响应，尝试直接回答")
            return {"status": "success", "answer": llm_response, "context": context}
        
        if parsed_response.get("done"):
            print("\n任务完成！")
            return {"status": "success", "answer": parsed_response.get("answer", "任务已完成"), "context": context}
        
        tool_call = parsed_response.get("tool_call")
        if not tool_call:
            print("未找到tool_call，任务完成")
            return {"status": "success", "answer": llm_response, "context": context}
        
        tool_name = tool_call.get("name")
        arguments = tool_call.get("arguments", {})
        
        print(f"执行工具调用: {tool_name}({arguments})")
        
        result = client.call_tool(tool_name, **arguments)
        print(f"工具执行结果: {result}")
        
        context.add_call(tool_name, arguments, result)
        
        if result.get("status") == "success":
            if "content" in result:
                context.set_variable(f"last_content", result["content"])
            if "files" in result:
                context.set_variable(f"last_files", result["files"])
    
    print("\n达到最大迭代次数，任务终止")
    return {"status": "success", "answer": f"已完成 {max_iterations} 轮工具调用，当前状态已记录", "context": context}


def test_chained_calls():
    client = ToolChatClient()
    
    test_dir = Path(__file__).parent
    test_file1 = test_dir / "1.txt"
    test_file2 = test_dir / "2.txt"
    result_file = test_dir / "result.txt"
    
    with open(test_file1, "w", encoding="utf-8") as f:
        f.write("10")
    with open(test_file2, "w", encoding="utf-8") as f:
        f.write("20")
    
    print("=== 测试1：文件搜索链式调用 ===")
    request1 = f"请查找 {test_dir} 目录下所有包含'chat'关键词的文件"
    print(f"用户请求: {request1}")
    result1 = execute_chained_tool_call(client, request1, max_iterations=3)
    print(f"结果: {result1.get('answer')}")
    
    print("\n=== 测试2：多文件操作 ===")
    request2 = f"读取 {test_file1} 和 {test_file2} 两个文件，文件内容都是正整数，把两个数相加的和写入 {result_file} 文件"
    print(f"用户请求: {request2}")
    result2 = execute_chained_tool_call(client, request2, max_iterations=5)
    print(f"结果: {result2.get('answer')}")
    
    print("\n=== 测试3：网页处理链式调用 ===")
    request3 = "访问 https://www.nsu.edu.cn/HTML/news/2024/06/article_3974.html 并总结页面内容，保存到 summary.txt"
    print(f"用户请求: {request3}")
    result3 = execute_chained_tool_call(client, request3, max_iterations=5)
    print(f"结果: {result3.get('answer')}")


if __name__ == "__main__":
    test_chained_calls()
