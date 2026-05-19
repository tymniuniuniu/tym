import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from practice01.llm_client import load_env, call_llm


class ChatHistoryManager:
    def __init__(self, max_rounds=5, max_context_length=3000):
        self.env_vars = load_env()
        self.chat_history = []
        self.max_rounds = max_rounds
        self.max_context_length = max_context_length
    
    def add_message(self, role, content):
        self.chat_history.append({"role": role, "content": content})
    
    def get_context_length(self):
        return sum(len(msg["content"]) for msg in self.chat_history)
    
    def get_round_count(self):
        user_messages = [msg for msg in self.chat_history if msg["role"] == "user"]
        return len(user_messages)
    
    def _generate_summary_prompt(self, messages_to_summarize):
        messages_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in messages_to_summarize])
        prompt = f"""请对以下聊天记录进行简洁总结：

{messages_text}

请用简短的语言总结上述对话的主要内容和关键点。"""
        return prompt
    
    def _call_summary_llm(self, prompt):
        base_url = self.env_vars.get("BASE_URL", "https://api.openai.com/v1")
        model = self.env_vars.get("MODEL", "gpt-3.5-turbo")
        api_key = self.env_vars.get("API_KEY", "")
        
        if not api_key:
            print("Error: API_KEY not found in .env file")
            return None
        
        try:
            response = call_llm(base_url, model, api_key, prompt)
            return response["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"Summary LLM call error: {e}")
            return None
    
    def should_compress(self):
        rounds = self.get_round_count()
        length = self.get_context_length()
        return rounds >= self.max_rounds or length >= self.max_context_length
    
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
        print(f"当前轮数: {self.get_round_count()}")
        print(f"当前上下文长度: {self.get_context_length()}")
        print(f"压缩前消息数: {total_messages}")
        print(f"总结消息数: {len(messages_to_summarize)}")
        print(f"保留消息数: {len(messages_to_keep)}")
        
        summary_prompt = self._generate_summary_prompt(messages_to_summarize)
        summary = self._call_summary_llm(summary_prompt)
        
        if summary:
            new_history = [{"role": "system", "content": f"以下是之前对话的总结：\n{summary}"}]
            new_history.extend(messages_to_keep)
            self.chat_history = new_history
            
            print(f"压缩成功！新上下文长度: {self.get_context_length()}")
            return True
        else:
            print("压缩失败，保留原记录")
            return False
    
    def get_history(self):
        return self.chat_history
    
    def clear_history(self):
        self.chat_history = []
    
    def print_history(self):
        print("\n=== 聊天历史 ===")
        for i, msg in enumerate(self.chat_history):
            print(f"{i+1}. {msg['role']}: {msg['content'][:50]}..." if len(msg['content']) > 50 else f"{i+1}. {msg['role']}: {msg['content']}")
        print("-" * 50)


def simulate_chat():
    manager = ChatHistoryManager(max_rounds=5, max_context_length=3000)
    
    test_messages = [
        ("user", "你好，我想了解一下人工智能的基本概念。"),
        ("assistant", "人工智能（AI）是计算机科学的一个分支，旨在创建能够执行通常需要人类智能的任务的系统。"),
        ("user", "那机器学习和深度学习是什么？"),
        ("assistant", "机器学习是AI的一个子集，它使用算法从数据中学习模式。深度学习是机器学习的一个子集，使用多层神经网络来模拟人脑的学习过程。"),
        ("user", "能举一些AI的实际应用例子吗？"),
        ("assistant", "当然，AI的应用非常广泛，包括：自动驾驶汽车、语音助手（如Siri、Alexa）、推荐系统（如Netflix、淘宝）、医疗诊断、金融风控等。"),
        ("user", "AI的发展前景如何？"),
        ("assistant", "AI的发展前景非常广阔，未来将在更多领域发挥重要作用，包括教育、医疗、交通、制造业等。同时，AI也带来了一些挑战，如就业影响、隐私保护等问题需要我们关注。"),
        ("user", "我应该如何学习AI？"),
        ("assistant", "学习AI可以从基础开始，包括数学（线性代数、概率论、统计学）、编程（Python）、机器学习算法等。可以通过在线课程、书籍、项目实践等方式进行学习。"),
    ]
    
    for role, content in test_messages:
        print(f"\n[{role}] {content[:50]}..." if len(content) > 50 else f"\n[{role}] {content}")
        
        manager.add_message(role, content)
        
        if manager.should_compress():
            print("\n检测到需要压缩聊天记录...")
            manager.compress_history()
        
        manager.print_history()


if __name__ == "__main__":
    simulate_chat()
