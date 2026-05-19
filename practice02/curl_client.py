import subprocess
import platform


def curl_request(url, method="GET", headers=None, data=None, timeout=30):
    command = ["curl", "-s", "-L"]
    
    if method:
        command.extend(["-X", method])
    
    if headers:
        for key, value in headers.items():
            command.extend(["-H", f"{key}: {value}"])
    
    if data:
        command.extend(["-d", data])
    
    command.extend(["--max-time", str(timeout)])
    
    command.append(url)
    
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout + 10
        )
        
        if result.returncode == 0:
            return {
                "status": "success",
                "content": result.stdout,
                "stderr": result.stderr
            }
        else:
            return {
                "status": "error",
                "content": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }
    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "content": "",
            "stderr": "Request timed out",
            "returncode": -1
        }
    except FileNotFoundError:
        return {
            "status": "error",
            "content": "",
            "stderr": "curl command not found",
            "returncode": -2
        }
    except Exception as e:
        return {
            "status": "error",
            "content": "",
            "stderr": str(e),
            "returncode": -3
        }


def main():
    url = "https://httpbin.org/get"
    
    print(f"Testing curl request to: {url}")
    print("-" * 50)
    
    result = curl_request(url)
    
    print(f"Status: {result['status']}")
    if result["status"] == "success":
        print(f"Content preview (first 500 chars):")
        print(result["content"][:500] + "..." if len(result["content"]) > 500 else result["content"])
    else:
        print(f"Error: {result['stderr']}")
        print(f"Return code: {result['returncode']}")


if __name__ == "__main__":
    main()
