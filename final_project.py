import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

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


class ChatLogger:
    LOG_DIR = r"D:\chat-log"
    LOG_FILE = os.path.join(LOG_DIR, "log.txt")
    
    def __init__(self):
        self.env_vars = load_env()
        self._ensure_log_dir()
    
    def _ensure_log_dir(self):
        if not os.path.exists(self.LOG_DIR):
            os.makedirs(self.LOG_DIR)
    
    def _generate_5w_prompt(self, chat_history):
        messages_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in chat_history])
        prompt = f"""请从以下聊天记录中提取关键信息，按照5W规则进行分析：

聊天记录：
{messages_text}

请按照以下格式输出：
- Who（谁）：
- What（做了什么事）：
- When（什么时候）：（如果没有则填"未提及"）
- Where（在何处）：（如果没有则填"未提及"）
- Why（为什么要做）：（如果没有则填"未提及"）

请简洁明了地提取关键信息。"""
        return prompt
    
    def extract_and_log(self, chat_history):
        if not chat_history:
            return False
        
        prompt = self._generate_5w_prompt(chat_history)
        base_url = self.env_vars.get("BASE_URL", "https://api.openai.com/v1")
        model = self.env_vars.get("MODEL", "gpt-3.5-turbo")
        api_key = self.env_vars.get("API_KEY", "")
        
        if not api_key:
            print("Error: API_KEY not found in .env file")
            return False
        
        try:
            response = call_llm(base_url, model, api_key, prompt)
            extracted_info = response["choices"][0]["message"]["content"]
            
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
            
            log_entry = f"\n{'='*60}\n"
            log_entry += f"时间: {timestamp}\n"
            log_entry += f"消息数量: {len(chat_history)}\n"
            log_entry += f"提取信息:\n{extracted_info}\n"
            
            with open(self.LOG_FILE, "a", encoding="utf-8") as f:
                f.write(log_entry)
            
            print(f"\n=== 5W关键信息提取完成 ===")
            print(f"已记录到: {self.LOG_FILE}")
            print(f"提取内容:\n{extracted_info}")
            
            return True
        except Exception as e:
            print(f"提取失败: {e}")
            return False
    
    def read_log(self):
        if not os.path.exists(self.LOG_FILE):
            return ""
        
        with open(self.LOG_FILE, "r", encoding="utf-8") as f:
            return f.read()
    
    def search_log(self, query):
        log_content = self.read_log()
        
        if not log_content:
            return "聊天历史日志为空"
        
        prompt = f"""根据以下聊天历史日志和用户查询，给出相关的回答：

聊天历史日志：
{log_content}

用户查询：{query}

请基于日志内容，回答用户的问题。如果日志中没有相关信息，请说明。"""
        
        base_url = self.env_vars.get("BASE_URL", "https://api.openai.com/v1")
        model = self.env_vars.get("MODEL", "gpt-3.5-turbo")
        api_key = self.env_vars.get("API_KEY", "")
        
        if not api_key:
            return "Error: API_KEY not found in .env file"
        
        try:
            response = call_llm(base_url, model, api_key, prompt)
            return response["choices"][0]["message"]["content"]
        except Exception as e:
            return f"搜索失败: {e}"
    
    def should_trigger_search(self, user_input):
        trigger_phrases = [
            "/search",
            "查找聊天历史",
            "搜索聊天记录",
            "查看历史",
            "历史记录",
            "之前聊的",
            "之前说的"
        ]
        
        user_input_lower = user_input.lower()
        
        if user_input_lower.startswith("/search"):
            return True
        
        for phrase in trigger_phrases:
            if phrase.lower() in user_input_lower:
                return True
        
        return False


def anythingllm_query(message):
    env_vars = load_env()
    
    api_key = env_vars.get("ANYTHINGLLM_API_KEY", "")
    workspace_slug = env_vars.get("ANYTHINGLLM_WORKSPACE_SLUG", "default")
    
    if not api_key:
        return {"status": "error", "message": "ANYTHINGLLM_API_KEY not found in .env file"}
    
    base_url = "http://localhost:3001/api/v1/workspace"
    url = f"{base_url}/{workspace_slug}/chat"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json; charset=utf-8"
    }
    
    payload = {
        "message": message,
        "stream": False
    }
    
    curl_command = [
        "curl",
        "-s",
        "-X", "POST",
        url,
        "-H", f"Authorization: Bearer {api_key}",
        "-H", "Content-Type: application/json; charset=utf-8",
        "-d", json.dumps(payload, ensure_ascii=False)
    ]
    
    try:
        result = subprocess.run(
            curl_command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120
        )
        
        if result.returncode == 0:
            try:
                response_data = json.loads(result.stdout)
                return {
                    "status": "success",
                    "content": response_data.get("text", ""),
                    "response": response_data
                }
            except json.JSONDecodeError:
                return {
                    "status": "error",
                    "message": "Failed to parse response",
                    "raw_response": result.stdout
                }
        else:
            return {
                "status": "error",
                "message": result.stderr,
                "returncode": result.returncode
            }
    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "message": "Request timed out"
        }
    except FileNotFoundError:
        return {
            "status": "error",
            "message": "curl command not found"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


class AIAgent:
    def __init__(self):
        self.env_vars = load_env()
        self.chat_history = []
        self.round_count = 0
        self.logger = ChatLogger()
        
        self.tools = {
            "web_search": {
                "name": "web_search",
                "description": "使用curl访问网页并返回内容",
                "parameters": {
                    "url": {"type": "string", "description": "网页URL", "required": True},
                    "method": {"type": "string", "description": "HTTP方法", "required": False},
                    "headers": {"type": "object", "description": "请求头", "required": False},
                    "data": {"type": "string", "description": "POST数据", "required": False}
                }
            },
            "search_files": {
                "name": "search_files",
                "description": "在指定目录下搜索包含关键词的文件",
                "parameters": {
                    "directory": {"type": "string", "description": "搜索目录", "required": True},
                    "keyword": {"type": "string", "description": "关键词", "required": True}
                }
            },
            "read_file": {
                "name": "read_file",
                "description": "读取指定文件的内容",
                "parameters": {
                    "file_path": {"type": "string", "description": "文件路径", "required": True}
                }
            },
            "write_file": {
                "name": "write_file",
                "description": "将内容写入指定文件",
                "parameters": {
                    "file_path": {"type": "string", "description": "文件路径", "required": True},
                    "content": {"type": "string", "description": "内容", "required": True}
                }
            },
            "list_files": {
                "name": "list_files",
                "description": "列出指定目录下的所有文件",
                "parameters": {
                    "directory": {"type": "string", "description": "目录路径", "required": True}
                }
            },
            "anythingllm_query": {
                "name": "anythingllm_query",
                "description": "查询文档仓库中的内容",
                "parameters": {
                    "message": {"type": "string", "description": "查询消息", "required": True}
                }
            }
        }
        
        self.system_prompt = """
你是一个AI智能体助手，具备多种工具调用能力。请根据用户的问题选择合适的工具：

可用工具：
1. web_search(url, method, headers, data): 访问网页获取信息
2. search_files(directory, keyword): 搜索目录下包含关键词的文件
3. read_file(file_path): 读取文件内容
4. write_file(file_path, content): 写入文件
5. list_files(directory): 列出目录文件
6. anythingllm_query(message): 查询文档仓库

链式调用规则：
- 你可以根据前一个工具的输出结果决定下一步调用哪个工具
- 如果任务已完成，直接给出最终回答

请按照JSON格式输出决策：
完成任务：{"done": true, "answer": "最终回答"}
继续调用：{"done": false, "tool_call": {"name": "工具名", "arguments": {"参数": "值"}}}
        """.strip()
    
    def extract_json_from_response(self, response_text):
        if not response_text:
            return None
        match = re.search(r'```json\s*([\s\S]*?)\s*```', response_text)
        if match:
            return match.group(1)
        match = re.search(r'```\s*([\s\S]*?)\s*```', response_text)
        if match:
            return match.group(1)
        return response_text
    
    def parse_llm_response(self, response_text):
        try:
            json_text = self.extract_json_from_response(response_text)
            if not json_text:
                return None
            parsed = json.loads(json_text)
            return parsed
        except json.JSONDecodeError:
            return None
        except Exception:
            return None
    
    def build_analysis_prompt(self, user_request, context):
        history_summary = context.get_history_summary()
        variables_summary = context.get_variables_summary()
        
        prompt = f"""
用户请求：{user_request}

已执行的步骤：
{history_summary if history_summary else "无"}

当前上下文变量：
{variables_summary if variables_summary else "无"}

可用工具：
1. web_search(url, method, headers, data): 访问网页
2. search_files(directory, keyword): 搜索文件
3. read_file(file_path): 读取文件
4. write_file(file_path, content): 写入文件
5. list_files(directory): 列出文件
6. anythingllm_query(message): 查询文档仓库

请分析并决定下一步操作。按照JSON格式输出：
完成任务：{{"done": true, "answer": "回答"}}
继续调用：{{"done": false, "tool_call": {{"name": "工具名", "arguments": {{}}}}}}
        """.strip()
        return prompt
    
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
            if not directory or not keyword:
                return {"status": "error", "message": "directory and keyword are required"}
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
            if not file_path or content is None:
                return {"status": "error", "message": "file_path and content are required"}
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
        
        elif tool_name == "anythingllm_query":
            message = kwargs.get("message")
            if not message:
                return {"status": "error", "message": "message is required"}
            return anythingllm_query(message)
        
        return {"status": "error", "message": f"Tool {tool_name} not implemented"}
    
    def execute_chained_call(self, user_request, max_iterations=10):
        context = ChainedCallContext(max_iterations=max_iterations)
        
        while not context.is_max_iterations_reached():
            context.increment_iteration()
            
            prompt = self.build_analysis_prompt(user_request, context)
            base_url = self.env_vars.get("BASE_URL", "https://api.openai.com/v1")
            model = self.env_vars.get("MODEL", "gpt-3.5-turbo")
            api_key = self.env_vars.get("API_KEY", "")
            
            if not api_key:
                return {"status": "error", "message": "API_KEY not configured"}
            
            try:
                response = call_llm(base_url, model, api_key, prompt)
                llm_response = response["choices"][0]["message"]["content"]
            except Exception as e:
                return {"status": "error", "message": f"LLM调用失败: {e}"}
            
            parsed_response = self.parse_llm_response(llm_response)
            
            if not parsed_response:
                return {"status": "success", "answer": llm_response, "context": context}
            
            if parsed_response.get("done"):
                return {"status": "success", "answer": parsed_response.get("answer", "任务已完成"), "context": context}
            
            tool_call = parsed_response.get("tool_call")
            if not tool_call:
                return {"status": "success", "answer": llm_response, "context": context}
            
            tool_name = tool_call.get("name")
            arguments = tool_call.get("arguments", {})
            
            result = self.call_tool(tool_name, **arguments)
            context.add_call(tool_name, arguments, result)
            
            if result.get("status") == "success":
                if "content" in result:
                    context.set_variable("last_content", result["content"])
        
        return {"status": "success", "answer": f"已完成 {max_iterations} 轮工具调用", "context": context}
    
    def chat(self, user_input):
        self.round_count += 1
        self.chat_history.append({"role": "user", "content": user_input})
        
        if self.logger.should_trigger_search(user_input):
            result = self.logger.search_log(user_input)
            self.chat_history.append({"role": "assistant", "content": result})
            return {"type": "search_result", "content": result}
        
        if self.round_count % 5 == 0:
            self.logger.extract_and_log(self.chat_history[-10:])
        
        base_url = self.env_vars.get("BASE_URL", "https://api.openai.com/v1")
        model = self.env_vars.get("MODEL", "gpt-3.5-turbo")
        api_key = self.env_vars.get("API_KEY", "")
        
        if not api_key:
            return {"type": "error", "content": "API_KEY not configured"}
        
        try:
            messages = [{"role": "system", "content": self.system_prompt}]
            messages.extend(self.chat_history[-10:])
            
            payload = {
                "model": model,
                "messages": messages,
                "stream": False
            }
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            }
            
            request = urllib.request.Request(
                f"{base_url.rstrip('/')}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST"
            )
            
            with urllib.request.urlopen(request, timeout=60) as response:
                result = json.loads(response.read().decode("utf-8"))
                answer = result["choices"][0]["message"]["content"]
                self.chat_history.append({"role": "assistant", "content": answer})
                return {"type": "chat", "content": answer}
        except Exception as e:
            return {"type": "error", "content": str(e)}


def run_demo():
    agent = AIAgent()
    
    print("=" * 60)
    print("          AI智能体开发教学项目 - 最终演示")
    print("=" * 60)
    print("\n本项目整合了以下功能模块：")
    print("  1. LLM调用基础 (practice01)")
    print("  2. curl网络访问 (practice02)")
    print("  3. 聊天记录管理与5W提取 (practice03)")
    print("  4. AnythingLLM集成 (practice04)")
    print("  5. 链式工具调用 (practice07)")
    print("=" * 60)
    
    while True:
        print("\n请选择演示功能：")
        print("1. 普通聊天")
        print("2. 链式工具调用")
        print("3. 聊天历史搜索")
        print("4. 退出")
        
        choice = input("\n输入选项 (1-4): ")
        
        if choice == "1":
            user_input = input("请输入消息: ")
            result = agent.chat(user_input)
            print(f"\n回答: {result.get('content', '无响应')}")
        
        elif choice == "2":
            user_request = input("请输入需要链式处理的请求: ")
            result = agent.execute_chained_call(user_request, max_iterations=5)
            print(f"\n结果: {result.get('answer', '无响应')}")
        
        elif choice == "3":
            query = input("请输入搜索关键词: ")
            result = agent.logger.search_log(query)
            print(f"\n搜索结果: {result}")
        
        elif choice == "4":
            print("退出程序...")
            break
        
        else:
            print("无效选项，请重新输入")


if __name__ == "__main__":
    run_demo()
