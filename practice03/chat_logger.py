import json
import os
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from practice01.llm_client import load_env, call_llm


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


class ChatHistoryManagerWithLogger:
    def __init__(self, max_rounds=5, max_context_length=3000, log_interval=5):
        self.env_vars = load_env()
        self.chat_history = []
        self.max_rounds = max_rounds
        self.max_context_length = max_context_length
        self.log_interval = log_interval
        self.logger = ChatLogger()
        self.round_count = 0
    
    def add_message(self, role, content):
        self.chat_history.append({"role": role, "content": content})
        if role == "user":
            self.round_count += 1
            self._check_log_trigger()
    
    def _check_log_trigger(self):
        if self.round_count > 0 and self.round_count % self.log_interval == 0:
            print(f"\n=== 达到{self.log_interval}轮，触发关键信息提取 ===")
            self.logger.extract_and_log(self.chat_history[-self.log_interval*2:])
    
    def get_context_length(self):
        return sum(len(msg["content"]) for msg in self.chat_history)
    
    def get_round_count(self):
        return self.round_count
    
    def should_compress(self):
        return self.round_count >= self.max_rounds or self.get_context_length() >= self.max_context_length
    
    def compress_history(self):
        if not self.should_compress():
            return False
        
        total_messages = len(self.chat_history)
        split_index = int(total_messages * 0.7)
        
        if split_index <= 0:
            return False
        
        messages_to_summarize = self.chat_history[:split_index]
        messages_to_keep = self.chat_history[split_index:]
        
        print(f"\n=== 触发聊天记录压缩 ===")
        
        prompt = f"""请对以下聊天记录进行简洁总结：

{chr(10).join([f"{msg['role']}: {msg['content']}" for msg in messages_to_summarize])}

请用简短的语言总结上述对话的主要内容和关键点。"""
        
        base_url = self.env_vars.get("BASE_URL", "https://api.openai.com/v1")
        model = self.env_vars.get("MODEL", "gpt-3.5-turbo")
        api_key = self.env_vars.get("API_KEY", "")
        
        if not api_key:
            print("Error: API_KEY not found in .env file")
            return False
        
        try:
            response = call_llm(base_url, model, api_key, prompt)
            summary = response["choices"][0]["message"]["content"]
            
            new_history = [{"role": "system", "content": f"以下是之前对话的总结：\n{summary}"}]
            new_history.extend(messages_to_keep)
            self.chat_history = new_history
            
            print(f"压缩成功！新上下文长度: {self.get_context_length()}")
            return True
        except Exception as e:
            print(f"压缩失败: {e}")
            return False
    
    def handle_input(self, user_input):
        if self.logger.should_trigger_search(user_input):
            print("\n=== 检测到搜索请求 ===")
            result = self.logger.search_log(user_input)
            return {"type": "search_result", "content": result}
        
        self.add_message("user", user_input)
        
        if self.should_compress():
            self.compress_history()
        
        return {"type": "chat", "history": self.chat_history}
    
    def get_history(self):
        return self.chat_history


def test_5w_extraction():
    print("=== 测试5W关键信息提取 ===")
    
    logger = ChatLogger()
    
    test_history = [
        {"role": "user", "content": "你好，我叫张三，我想了解AI学习路径。"},
        {"role": "assistant", "content": "您好张三！学习AI可以从Python编程开始，然后学习数学基础，再学习机器学习算法。"},
        {"role": "user", "content": "我现在在北京，每天晚上有2小时学习时间。"},
        {"role": "assistant", "content": "在北京学习资源很多。每天2小时的话，可以分阶段学习，先打好基础。"},
        {"role": "user", "content": "我想在半年内找到AI相关工作，应该怎么规划？"},
        {"role": "assistant", "content": "半年时间足够了！建议先花1个月学Python和数学，2个月学机器学习，2个月做项目，最后1个月准备面试。"},
    ]
    
    logger.extract_and_log(test_history)
    
    print("\n=== 测试搜索功能 ===")
    result = logger.search_log("张三想做什么？")
    print(f"搜索结果: {result}")


if __name__ == "__main__":
    test_5w_extraction()
