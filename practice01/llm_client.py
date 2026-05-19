import json
import os
import time
import urllib.request
import urllib.error
from pathlib import Path


def load_env(env_path=None):
    if env_path is None:
        env_path = Path(__file__).parent.parent / ".env"
    env_vars = {}
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    env_vars[key.strip()] = value.strip()
    return env_vars


def call_llm(base_url, model, api_key, prompt):
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False
    }

    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def calculate_metrics(response_data, elapsed_time):
    if "usage" in response_data:
        prompt_tokens = response_data["usage"].get("prompt_tokens", 0)
        completion_tokens = response_data["usage"].get("completion_tokens", 0)
        total_tokens = response_data["usage"].get("total_tokens", 0)
    else:
        content = response_data.get("choices", [{}])[0].get("message", {}).get("content", "")
        completion_tokens = len(content.split())
        prompt_tokens = 0
        total_tokens = completion_tokens

    tokens_per_second = (completion_tokens / elapsed_time) if elapsed_time > 0 else 0

    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "elapsed_time": elapsed_time,
        "tokens_per_second": tokens_per_second
    }


def main():
    env_vars = load_env()

    base_url = env_vars.get("BASE_URL", "https://api.openai.com/v1")
    model = env_vars.get("MODEL", "gpt-3.5-turbo")
    api_key = env_vars.get("API_KEY", "")

    if not api_key:
        print("Error: API_KEY not found in .env file")
        return

    prompt = "Hello, how are you?"

    print(f"Model: {model}")
    print(f"Base URL: {base_url}")
    print(f"Prompt: {prompt}")
    print("-" * 50)

    start_time = time.time()
    try:
        response = call_llm(base_url, model, api_key, prompt)
        elapsed_time = time.time() - start_time

        metrics = calculate_metrics(response, elapsed_time)

        print(f"Response: {response['choices'][0]['message']['content']}")
        print("-" * 50)
        print(f"Prompt Tokens: {metrics['prompt_tokens']}")
        print(f"Completion Tokens: {metrics['completion_tokens']}")
        print(f"Total Tokens: {metrics['total_tokens']}")
        print(f"Time Elapsed: {metrics['elapsed_time']:.2f}s")
        print(f"Token Speed: {metrics['tokens_per_second']:.2f} tokens/s")

    except urllib.error.HTTPError as e:
        print(f"HTTP Error: {e.code} - {e.reason}")
        error_body = e.read().decode("utf-8")
        print(f"Response: {error_body}")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
