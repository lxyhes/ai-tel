"""
GPT Voice Assistant - 图形界面版本
支持模型切换、语音对话和文本对话
"""
import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
from PIL import Image, ImageTk
import queue
import time
import wave

from gpt_service_api import GPTBot
from ollama_service_api import OllamaBot
from paddle_service_api import NLPService
from audio_recorder import record_audio
from audio_player import play_audio
from utils import get_json


class VoiceAssistantGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("GPT Voice Assistant")
        self.root.geometry("900x700")
        
        # 加载配置
        self.settings_file = os.path.join(os.path.dirname(
            os.path.abspath(__file__)), 'resource/settings.json')
        self.settings = get_json(self.settings_file)
        
        # 初始化NLP服务（用于语音识别和合成）
        self.nlp_service = None
        if 'nlp_service' in self.settings:
            try:
                self.nlp_service = NLPService(self.settings['nlp_service'])
            except Exception as e:
                print(f"NLP服务初始化失败: {e}")
        
        # 初始化模型
        self.models = {}
        if 'openai' in self.settings:
            try:
                self.models['OpenAI'] = GPTBot(self.settings['openai'])
                print("✅ OpenAI 模型加载成功")
            except Exception as e:
                print(f"⚠️ OpenAI 初始化失败: {e}")
        
        if 'ollama' in self.settings:
            try:
                # 测试 Ollama 连接
                ollama_bot = OllamaBot(self.settings['ollama'])
                # 简单测试是否能连接
                import requests
                test_url = f"{self.settings['ollama'].get('base_url', 'http://localhost:11434')}/api/tags"
                response = requests.get(test_url, timeout=2)
                if response.status_code == 200:
                    self.models['Ollama'] = ollama_bot
                    print("✅ Ollama 模型加载成功")
                else:
                    print(f"⚠️ Ollama 服务响应异常: {response.status_code}")
            except Exception as e:
                print(f"⚠️ Ollama 初始化失败: {e}")
                print("   提示: 请确保 Ollama 已启动并拉取了相应模型")
        
        if not self.models:
            messagebox.showerror("错误", "至少需要配置一个大模型服务！")
            sys.exit(1)
        
        # 当前模型
        self.current_model_name = tk.StringVar(value=list(self.models.keys())[0])
        self.current_model = self.models[self.current_model_name.get()]
        
        # 消息队列（用于线程间通信）
        self.message_queue = queue.Queue()
        
        # 语音通话状态
        self.is_calling = False
        self.call_thread = None
        
        # 创建界面
        self.create_widgets()
        
        # 启动消息处理
        self.process_messages()
    
    def create_widgets(self):
        """创建界面组件"""
        # ===== 顶部：模型选择和控制 =====
        control_frame = ttk.Frame(self.root, padding="10")
        control_frame.pack(fill=tk.X)
        
        # 模型选择
        ttk.Label(control_frame, text="选择模型:", font=("微软雅黑", 10)).pack(side=tk.LEFT, padx=5)
        model_combo = ttk.Combobox(
            control_frame, 
            textvariable=self.current_model_name,
            values=list(self.models.keys()),
            state="readonly",
            width=15,
            font=("微软雅黑", 10)
        )
        model_combo.pack(side=tk.LEFT, padx=5)
        model_combo.bind('<<ComboboxSelected>>', self.on_model_change)
        
        # 切换按钮
        ttk.Button(
            control_frame, 
            text="切换模型", 
            command=self.switch_model,
            width=10
        ).pack(side=tk.LEFT, padx=5)
        
        # 状态标签
        self.status_label = ttk.Label(
            control_frame, 
            text=f"当前: {self.current_model_name.get()}",
            foreground="green",
            font=("微软雅黑", 9)
        )
        self.status_label.pack(side=tk.RIGHT, padx=5)
        
        # ===== 中部：对话历史显示 =====
        chat_frame = ttk.Frame(self.root, padding="10")
        chat_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(chat_frame, text="对话历史:", font=("微软雅黑", 11, "bold")).pack(anchor=tk.W)
        
        self.chat_display = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            font=("微软雅黑", 10),
            bg="#f5f5f5",
            state=tk.DISABLED
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 配置文本标签样式
        self.chat_display.tag_config("user", foreground="#0066cc", font=("微软雅黑", 10, "bold"))
        self.chat_display.tag_config("assistant", foreground="#008800", font=("微软雅黑", 10))
        self.chat_display.tag_config("system", foreground="#888888", font=("微软雅黑", 9, "italic"))
        
        # ===== 底部：输入框和按钮 =====
        input_frame = ttk.Frame(self.root, padding="10")
        input_frame.pack(fill=tk.X)
        
        ttk.Label(input_frame, text="输入问题:", font=("微软雅黑", 10)).pack(anchor=tk.W)
        
        # 输入框
        self.input_text = tk.Text(
            input_frame,
            height=3,
            font=("微软雅黑", 10),
            wrap=tk.WORD
        )
        self.input_text.pack(fill=tk.X, pady=5)
        self.input_text.bind('<Control-Return>', lambda e: self.send_message())
        
        # 按钮框架
        btn_frame = ttk.Frame(input_frame)
        btn_frame.pack(fill=tk.X)
        
        ttk.Button(
            btn_frame,
            text="发送 (Ctrl+Enter)",
            command=self.send_message,
            width=15
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            btn_frame,
            text="清空对话",
            command=self.clear_chat,
            width=10
        ).pack(side=tk.LEFT, padx=2)
        
        # 语音通话按钮
        self.call_button = ttk.Button(
            btn_frame,
            text="🎤 开始语音通话",
            command=self.toggle_voice_call,
            width=15,
            style='Call.TButton'
        )
        self.call_button.pack(side=tk.RIGHT, padx=2)
        
        # 配置按钮样式
        style = ttk.Style()
        style.configure('Call.TButton', foreground='green', font=('微软雅黑', 10, 'bold'))
        style.configure('Calling.TButton', foreground='red', font=('微软雅黑', 10, 'bold'))
        
        # 提示信息
        hint_label = ttk.Label(
            input_frame,
            text="提示: Ctrl+Enter 发送 | 语音通话需要配置 PaddleSpeech 服务",
            font=("微软雅黑", 8),
            foreground="#666666"
        )
        hint_label.pack(anchor=tk.E)
        
        # 添加欢迎消息
        self.add_message("system", f"欢迎使用 GPT Voice Assistant！\n已加载模型: {', '.join(self.models.keys())}\n当前使用: {self.current_model_name.get()}")
    
    def add_message(self, role, message):
        """添加消息到聊天显示区"""
        self.chat_display.config(state=tk.NORMAL)
        
        if role == "user":
            self.chat_display.insert(tk.END, f"\n你:\n", "user")
            self.chat_display.insert(tk.END, f"{message}\n\n")
        elif role == "assistant":
            model_name = self.current_model_name.get()
            self.chat_display.insert(tk.END, f"{model_name}:\n", "assistant")
            self.chat_display.insert(tk.END, f"{message}\n\n")
        elif role == "system":
            self.chat_display.insert(tk.END, f"[系统] {message}\n\n", "system")
        
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)
    
    def on_model_change(self, event=None):
        """模型选择改变时的处理"""
        pass  # 实际切换在 switch_model 中处理
    
    def switch_model(self):
        """切换模型"""
        new_model = self.current_model_name.get()
        if new_model in self.models:
            self.current_model = self.models[new_model]
            self.status_label.config(text=f"当前: {new_model}", foreground="green")
            self.add_message("system", f"已切换到模型: {new_model}")
        else:
            self.status_label.config(text="切换失败", foreground="red")
            messagebox.showerror("错误", f"模型 {new_model} 不存在！")
    
    def send_message(self):
        """发送消息"""
        user_input = self.input_text.get("1.0", tk.END).strip()
        if not user_input:
            return
        
        # 清空输入框
        self.input_text.delete("1.0", tk.END)
        
        # 显示用户消息
        self.add_message("user", user_input)
        
        # 禁用发送按钮，显示等待状态
        self.root.config(cursor="wait")
        
        # 在新线程中调用模型
        thread = threading.Thread(target=self.get_model_response, args=(user_input,))
        thread.daemon = True
        thread.start()
    
    def get_model_response(self, user_input):
        """获取模型回复（在后台线程中执行）"""
        try:
            response = self.current_model.feed_prompt(user_input)
            self.message_queue.put(("response", response))
        except Exception as e:
            self.message_queue.put(("error", str(e)))
    
    def process_messages(self):
        """处理消息队列（在主线程中执行）"""
        try:
            while True:
                msg_type, msg_data = self.message_queue.get_nowait()
                
                if msg_type == "response":
                    self.add_message("assistant", msg_data)
                    self.root.config(cursor="")
                elif msg_type == "error":
                    self.add_message("system", f"错误: {msg_data}")
                    self.root.config(cursor="")
                    messagebox.showerror("错误", f"获取回复失败:\n{msg_data}")
                elif msg_type == "status":
                    # 更新状态栏显示
                    self.status_label.config(text=msg_data, foreground="blue")
                elif msg_type == "asr_result":
                    # 显示识别结果
                    self.add_message("system", f"🎤 识别到: {msg_data}")
                elif msg_type == "call_ended":
                    # 通话结束
                    self.is_calling = False
                    self.call_button.config(text="🎤 开始语音通话", style='Call.TButton')
                    self.status_label.config(text=f"当前: {self.current_model_name.get()}", foreground="green")
        except queue.Empty:
            pass
        
        # 继续检查消息队列
        self.root.after(100, self.process_messages)
    
    def clear_chat(self):
        """清空对话历史"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.delete("1.0", tk.END)
        self.chat_display.config(state=tk.DISABLED)
        self.add_message("system", "对话已清空")
    
    def toggle_voice_call(self):
        """切换语音通话状态"""
        if not self.nlp_service:
            messagebox.showwarning("警告", 
                "语音通话需要配置 PaddleSpeech 服务！\n\n"
                "请在 settings.json 中配置 asr_url 和 tts_url")
            return
        
        if self.is_calling:
            # 停止通话
            self.stop_voice_call()
        else:
            # 开始通话
            self.start_voice_call()
    
    def start_voice_call(self):
        """开始语音通话"""
        self.is_calling = True
        self.call_button.config(text="🛑 结束通话", style='Calling.TButton')
        self.add_message("system", "🎤 语音通话已开始\n请说话，我会自动识别并回复...")
        
        # 在新线程中运行语音通话
        self.call_thread = threading.Thread(target=self.voice_call_loop, daemon=True)
        self.call_thread.start()
    
    def stop_voice_call(self):
        """停止语音通话"""
        self.is_calling = False
        self.call_button.config(text="🎤 开始语音通话", style='Call.TButton')
        self.add_message("system", "🛑 语音通话已结束")
        
        if self.call_thread:
            self.call_thread.join(timeout=2)
            self.call_thread = None
    
    def voice_call_loop(self):
        """语音通话循环（在后台线程中执行）"""
        while self.is_calling:
            try:
                # 1. 录音 5 秒
                temp_audio_path = 'temp_call.wav'
                self.message_queue.put(("status", "正在录音..."))
                record_audio(temp_audio_path, 5)
                
                if not self.is_calling:
                    break
                
                # 2. 语音识别
                self.message_queue.put(("status", "正在识别语音..."))
                query_text = self.nlp_service.get_asr_result(temp_audio_path)
                
                if not query_text:
                    self.message_queue.put(("status", "未识别到语音，请重试..."))
                    time.sleep(1)
                    continue
                
                self.message_queue.put(("asr_result", query_text))
                
                # 3. 获取 AI 回复
                self.message_queue.put(("status", f"{self.current_model_name.get()} 正在思考..."))
                response_text = self.current_model.feed_prompt(query_text)
                self.message_queue.put(("response", response_text))
                
                # 4. 文本转语音
                self.message_queue.put(("status", "正在生成语音..."))
                temp_response_audio_path = 'temp_response.wav'
                success = self.nlp_service.get_tts_result(response_text, temp_response_audio_path)
                
                if success and self.is_calling:
                    # 5. 播放语音
                    self.message_queue.put(("status", "正在播放回复..."))
                    play_audio(temp_response_audio_path)
                
                # 6. 清理临时文件
                try:
                    if os.path.exists(temp_audio_path):
                        os.remove(temp_audio_path)
                    if os.path.exists(temp_response_audio_path):
                        os.remove(temp_response_audio_path)
                except:
                    pass
                
                if not self.is_calling:
                    break
                    
            except Exception as e:
                self.message_queue.put(("error", f"语音通话错误: {str(e)}"))
                time.sleep(1)
        
        self.message_queue.put(("call_ended", None))



def main():
    root = tk.Tk()
    
    # 尝试设置图标
    try:
        root.iconbitmap(default='resource/icon.ico')
    except:
        pass
    
    app = VoiceAssistantGUI(root)
    
    # 设置窗口最小大小
    root.minsize(800, 600)
    
    root.mainloop()


if __name__ == '__main__':
    main()
