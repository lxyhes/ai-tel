import requests
import json
import traceback


class OllamaBot():
    def __init__(self, settings):
        self.base_url = settings.get('base_url', 'http://localhost:11434')
        self.model = settings.get('model', 'gemma2:2b')
        self.temperature = settings.get('temperature', 0.5)
        self.max_tokens = settings.get('max_tokens', 1024)

    def feed_prompt(self, text):
        """使用 Ollama API 进行对话"""
        try:
            url = f"{self.base_url}/api/generate"
            
            payload = {
                "model": self.model,
                "prompt": text,
                "stream": False,
                "options": {
                    "temperature": self.temperature,
                    "num_predict": self.max_tokens
                }
            }
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            message = result.get('response', '').strip()
            
            # 清理响应中的问号前缀（如果存在）
            if '？' in message:
                message = message.split('？')[-1]
            
            return message
            
        except Exception as e:
            traceback.print_exc()
            return f"Ollama 调用失败: {str(e)}"
