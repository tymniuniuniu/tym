import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from practice01.llm_client import load_env, call_llm
from practice02.curl_client import curl_request
from practice04.chat_logger import anythingllm_query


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
            "anythingllm_query": {
                "name": "anythingllm_query",
                "description": "查询文档仓库中的内容，当用户提到'文档仓库'、'文件仓库'、'仓库'时使用此工具",
                "parameters": {
                    "message": {
                        "type": "string",
                        "description": "用户的查询消息",
                        "required": True
                    }
                }
            }
        }
        
        self.system_prompt = """
你是一个AI助手，可以调用工具来帮助用户。请根据用户的问题选择合适的工具：

可用工具：
1. web_search: 用于访问网页获取信息
2. anythingllm_query: 用于查询文档仓库中的内容，当用户提到"文档仓库"、"文件仓库"、"仓库"时使用此工具

如果用户的问题涉及文档仓库、文件仓库或仓库相关内容，请使用anythingllm_query工具。
如果用户需要搜索网页信息，请使用web_search工具。
如果不需要调用工具，可以直接回答用户。
        """.strip()
    
    def get_tool_list(self):
        return self.tools
    
    def get_system_prompt(self):
        return self.system_prompt
    
    def should_trigger_anythingllm(self, user_input):
        trigger_phrases = [
            "文档仓库",
            "文件仓库",
            "仓库",
            "知识库",
            "文档库",
            "资料库"
        ]
        
        user_input_lower = user_input.lower()
        
        for phrase in trigger_phrases:
            if phrase.lower() in user_input_lower:
                return True
        
        return False
    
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
        
        elif tool_name == "anythingllm_query":
            message = kwargs.get("message")
            if not message:
                return {"status": "error", "message": "message is required"}
            
            return anythingllm_query(message)
        
        return {"status": "error", "message": f"Tool {tool_name} not implemented"}
    
    def handle_input(self, user_input):
        if self.should_trigger_anythingllm(user_input):
            print("\n=== 检测到仓库查询请求 ===")
            result = self.call_tool("anythingllm_query", message=user_input)
            return {"type": "anythingllm_result", "content": result}
        
        return {"type": "chat", "message": user_input}


def main():
    client = ToolChatClient()
    
    print("Tool Chat Client initialized")
    print("Available tools:", list(client.tools.keys()))
    print("-" * 50)
    
    test_cases = [
        "帮我搜索一下天气",
        "文档仓库里有什么内容？",
        "请查询文件仓库中的项目文档",
        "仓库里的API文档在哪里？"
    ]
    
    for test_input in test_cases:
        print(f"\n用户输入: {test_input}")
        result = client.handle_input(test_input)
        print(f"处理类型: {result['type']}")
        if result['type'] == 'anythingllm_result':
            print(f"状态: {result['content']['status']}")
            if result['content']['status'] == 'success':
                print(f"内容预览: {result['content']['content'][:100]}..." if len(result['content']['content']) > 100 else result['content']['content'])
            else:
                print(f"错误: {result['content'].get('message', 'Unknown error')}")


if __name__ == "__main__":
    main()
