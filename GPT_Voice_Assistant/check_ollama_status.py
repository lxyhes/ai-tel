import requests
import json

def check_ollama_status():
    """检查 Ollama 服务状态和可用模型"""
    
    base_url = "http://localhost:11434"
    
    print("=" * 50)
    print("Ollama 服务诊断工具")
    print("=" * 50)
    
    # 1. 检查 Ollama 服务是否运行
    print("\n[1] 检查 Ollama 服务状态...")
    try:
        response = requests.get(f"{base_url}/api/tags", timeout=5)
        if response.status_code == 200:
            print("✓ Ollama 服务正在运行")
        else:
            print(f"✗ Ollama 服务返回异常状态码: {response.status_code}")
            return
    except requests.exceptions.ConnectionError:
        print("✗ 无法连接到 Ollama 服务")
        print("\n解决方案:")
        print("  1. 确保 Ollama 已安装")
        print("  2. 在终端运行: ollama serve")
        print("  3. 或者启动 Ollama 应用程序")
        return
    except Exception as e:
        print(f"✗ 检查失败: {str(e)}")
        return
    
    # 2. 列出已安装的模型
    print("\n[2] 已安装的模型列表:")
    try:
        models_data = response.json()
        models = models_data.get('models', [])
        
        if not models:
            print("  ⚠ 没有安装任何模型")
            print("\n建议安装模型:")
            print("  ollama pull gemma2:2b")
            print("  或")
            print("  ollama pull llama3.2:1b")
        else:
            for model in models:
                model_name = model.get('name', 'unknown')
                size = model.get('size', 0)
                size_gb = size / (1024**3) if size else 0
                print(f"  ✓ {model_name} ({size_gb:.2f} GB)")
                
    except Exception as e:
        print(f"  ✗ 获取模型列表失败: {str(e)}")
    
    # 3. 测试特定模型
    print("\n[3] 测试配置的模型 (gemma2:2b)...")
    test_payload = {
        "model": "gemma2:2b",
        "prompt": "Hello",
        "stream": False
    }
    
    try:
        response = requests.post(
            f"{base_url}/api/generate",
            json=test_payload,
            timeout=10
        )
        
        if response.status_code == 200:
            print("  ✓ gemma2:2b 模型可用")
        elif response.status_code == 404:
            print("  ✗ gemma2:2b 模型未找到")
            print("\n解决方案:")
            print("  运行以下命令下载模型:")
            print("  ollama pull gemma2:2b")
            print("\n或使用其他已安装的模型，修改 settings.json 中的 model 字段")
        else:
            print(f"  ✗ 测试失败，状态码: {response.status_code}")
            print(f"  响应: {response.text}")
            
    except Exception as e:
        print(f"  ✗ 测试失败: {str(e)}")
    
    # 4. 测试 Chat API
    print("\n[4] 测试 Chat API...")
    chat_payload = {
        "model": "gemma2:2b",
        "messages": [{"role": "user", "content": "Hello"}],
        "stream": False
    }
    
    try:
        response = requests.post(
            f"{base_url}/api/chat",
            json=chat_payload,
            timeout=10
        )
        
        if response.status_code == 200:
            print("  ✓ Chat API 正常工作")
        elif response.status_code == 404:
            print("  ✗ Chat API 返回 404")
            print("  可能原因: 模型不存在或 Ollama 版本过旧")
        else:
            print(f"  ✗ Chat API 测试失败，状态码: {response.status_code}")
            
    except Exception as e:
        print(f"  ✗ Chat API 测试失败: {str(e)}")
    
    print("\n" + "=" * 50)
    print("诊断完成")
    print("=" * 50)

if __name__ == "__main__":
    check_ollama_status()
