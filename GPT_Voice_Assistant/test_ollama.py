"""
直接测试 Ollama 服务
不需要语音功能，仅测试大模型对话
"""
from ollama_service_api import OllamaBot


def main():
    print("="*50)
    print("Ollama 模型测试")
    print("="*50)
    
    # 配置 Ollama
    settings = {
        "base_url": "http://localhost:11434",
        "model": "gemma2:2b",
        "temperature": 0.5,
        "max_tokens": 1024
    }
    
    print(f"\n正在连接 Ollama: {settings['base_url']}")
    print(f"使用模型: {settings['model']}\n")
    
    try:
        # 创建 Ollama Bot
        bot = OllamaBot(settings)
        
        # 测试对话
        test_questions = [
            "你好，请介绍一下自己",
            "今天天气怎么样？",
            "讲个笑话吧"
        ]
        
        for i, question in enumerate(test_questions, 1):
            print(f"\n问题 {i}: {question}")
            print("-" * 50)
            response = bot.feed_prompt(question)
            print(f"回答: {response}")
            print()
        
        print("\n" + "="*50)
        print("测试完成！")
        print("="*50)
        
        # 交互式对话
        print("\n进入交互模式 (输入 'quit' 退出):")
        while True:
            user_input = input("\n你: ")
            if user_input.lower() in ['quit', 'exit', 'q']:
                break
            if user_input.strip():
                response = bot.feed_prompt(user_input)
                print(f"AI: {response}")
    
    except Exception as e:
        print(f"\n错误: {e}")
        print("\n请确保:")
        print("1. Ollama 已安装并启动")
        print("2. 已拉取模型: ollama pull gemma2:2b")
        print("3. Ollama 服务运行在 http://localhost:11434")


if __name__ == '__main__':
    main()
