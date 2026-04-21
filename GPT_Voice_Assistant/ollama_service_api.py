import requests
import json
import traceback


class OllamaBot():
    def __init__(self, settings):
        self.base_url = settings.get('base_url', 'http://localhost:11434')
        self.model = settings.get('model', 'gemma2:2b')
        self.temperature = settings.get('temperature', 0.5)
        self.max_tokens = settings.get('max_tokens', 1024)

    def feed_prompt(self, text, callback=None):
        """使用 Ollama API 进行对话
        Args:
            text: 用户输入
            callback: 可选的回调函数，用于流式输出，接收 (text_chunk, is_complete) 参数
        """
        try:
            url = f"{self.base_url}/api/chat"
            
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "user", "content": text}
                ],
                "stream": callback is not None,  # 如果有回调则启用流式
                "options": {
                    "temperature": self.temperature,
                    "num_predict": self.max_tokens
                }
            }
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            if callback:
                # 流式输出模式
                full_response = []
                response = requests.post(url, json=payload, headers=headers, stream=True)
                response.raise_for_status()
                
                for line in response.iter_lines():
                    if line:
                        try:
                            chunk = json.loads(line)
                            content = chunk.get('message', {}).get('content', '')
                            if content:
                                full_response.append(content)
                                # 回调传递当前内容和是否完成
                                callback(''.join(full_response), False)
                        except json.JSONDecodeError:
                            continue
                
                final_message = ''.join(full_response).strip()
                callback(final_message, True)  # 标记完成
                return final_message
            else:
                # 普通模式
                response = requests.post(url, json=payload, headers=headers)
                response.raise_for_status()
                
                result = response.json()
                message = result.get('message', {}).get('content', '').strip()
                
                # 清理响应中的问号前缀（如果存在）
                if '？' in message:
                    message = message.split('？')[-1]
                
                return message
            
        except Exception as e:
            traceback.print_exc()
            if callback:
                callback(f"Ollama 调用失败: {str(e)}", True)
            return f"Ollama 调用失败: {str(e)}"
