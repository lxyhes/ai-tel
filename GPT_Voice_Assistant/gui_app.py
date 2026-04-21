"""
GPT Voice Assistant - 图形界面版本
支持模型切换、语音对话和文本对话
"""
import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import queue
import time

try:
    import markdown
    HAS_MARKDOWN = True
except ImportError:
    HAS_MARKDOWN = False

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
        self.root.configure(bg='#f5f5f5')
        
        # 加载配置
        self.settings_file = os.path.join(os.path.dirname(
            os.path.abspath(__file__)), 'resource/settings.json')
        self.settings = get_json(self.settings_file)
        
        # 初始化NLP服务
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
                ollama_bot = OllamaBot(self.settings['ollama'])
                import requests
                test_url = f"{self.settings['ollama'].get('base_url', 'http://localhost:11434')}/api/tags"
                response = requests.get(test_url, timeout=2)
                if response.status_code == 200:
                    self.models['Ollama'] = ollama_bot
                    print("✅ Ollama 模型加载成功")
            except Exception as e:
                print(f"⚠️ Ollama 初始化失败: {e}")
        
        if not self.models:
            messagebox.showerror("错误", "至少需要配置一个大模型服务！")
            sys.exit(1)
        
        self.current_model_name = tk.StringVar(value=list(self.models.keys())[0])
        self.current_model = self.models[self.current_model_name.get()]
        
        self.message_queue = queue.Queue()
        self.is_calling = False
        self.call_thread = None
        
        self.create_widgets()
        self.process_messages()
    
    def create_widgets(self):
        # 顶部控制栏
        control_frame = tk.Frame(self.root, bg='#ffffff', height=60)
        control_frame.pack(fill=tk.X, padx=5, pady=5)
        control_frame.pack_propagate(False)
        
        title = tk.Label(control_frame, text="🎙️ GPT Voice Assistant", 
                        font=("微软雅黑", 14, "bold"), bg='#ffffff', fg='#2c3e50')
        title.pack(side=tk.LEFT, padx=15, pady=10)
        
        tk.Label(control_frame, text="模型:", font=("微软雅黑", 10), bg='#ffffff').pack(side=tk.LEFT, padx=5)
        
        model_combo = ttk.Combobox(control_frame, textvariable=self.current_model_name,
                                   values=list(self.models.keys()), state="readonly", width=12)
        model_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(control_frame, text="切换", command=self.switch_model, width=8).pack(side=tk.LEFT, padx=5)
        
        self.status_label = tk.Label(control_frame, text=f"当前: {self.current_model_name.get()}",
                                     font=("微软雅黑", 10, "bold"), bg='#ffffff', fg='#4CAF50')
        self.status_label.pack(side=tk.RIGHT, padx=15)
        
        # 对话显示区
        chat_container = tk.Frame(self.root, bg='#ffffff')
        chat_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        chat_title = tk.Label(chat_container, text="💬 对话历史", 
                             font=("微软雅黑", 11, "bold"), bg='#ffffff', fg='#2c3e50')
        chat_title.pack(anchor=tk.W, padx=10, pady=(5, 0))
        
        self.chat_display = scrolledtext.ScrolledText(chat_container, wrap=tk.WORD,
                                                       font=("微软雅黑", 10), bg='#fafafa',
                                                       fg='#000000', padx=15, pady=10,
                                                       state=tk.DISABLED, relief=tk.FLAT)
        self.chat_display.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 输入区
        input_frame = tk.Frame(self.root, bg='#ffffff')
        input_frame.pack(fill=tk.X, padx=5, pady=5)
        
        tk.Label(input_frame, text="✏️ 输入问题", 
                font=("微软雅黑", 10, "bold"), bg='#ffffff', fg='#2c3e50').pack(anchor=tk.W, padx=10)
        
        # 输入框容器
        input_container = tk.Frame(input_frame, bg='#e0e0e0', bd=1, relief=tk.SOLID)
        input_container.pack(fill=tk.X, padx=10, pady=8)
        
        self.input_text = tk.Text(input_container, height=4, font=("微软雅黑", 11),
                                  wrap=tk.WORD, bg='#ffffff', fg='#000000',
                                  relief=tk.FLAT, borderwidth=0,
                                  insertbackground='#000000', selectbackground='#BBDEFB',
                                  padx=10, pady=10)
        self.input_text.pack(fill=tk.X, expand=True)
        self.input_text.bind('<Control-Return>', lambda e: self.send_message())
        
        # 按钮区
        btn_frame = tk.Frame(input_frame, bg='#ffffff')
        btn_frame.pack(fill=tk.X, padx=10, pady=5)
        
        left_btns = tk.Frame(btn_frame, bg='#ffffff')
        left_btns.pack(side=tk.LEFT)
        
        # 发送按钮 - 蓝色
        send_btn = tk.Button(left_btns, text="✉ 发送 (Ctrl+Enter)", command=self.send_message,
                            font=("微软雅黑", 10, "bold"), bg='#2196F3', fg='white',
                            activebackground='#1976D2', activeforeground='white',
                            relief=tk.FLAT, padx=20, pady=8, cursor='hand2')
        send_btn.pack(side=tk.LEFT, padx=5)
        
        # 清空按钮 - 灰色
        clear_btn = tk.Button(left_btns, text="🗑 清空", command=self.clear_chat,
                             font=("微软雅黑", 10), bg='#9E9E9E', fg='white',
                             activebackground='#757575', activeforeground='white',
                             relief=tk.FLAT, padx=15, pady=8, cursor='hand2')
        clear_btn.pack(side=tk.LEFT, padx=5)
        
        # 语音通话按钮 - 绿色
        self.call_button = tk.Button(btn_frame, text="🎙 开始语音通话", command=self.toggle_voice_call,
                                     font=("微软雅黑", 10, "bold"), bg='#4CAF50', fg='white',
                                     activebackground='#388E3C', activeforeground='white',
                                     relief=tk.FLAT, padx=20, pady=8, cursor='hand2')
        self.call_button.pack(side=tk.RIGHT, padx=5)
        
        # 提示
        tk.Label(input_frame, text="💡 Ctrl+Enter 发送", 
                font=("微软雅黑", 8), bg='#ffffff', fg='#9E9E9E').pack(anchor=tk.E, padx=10)
        
        self.add_message("system", f"欢迎使用 GPT Voice Assistant！\n已加载模型: {', '.join(self.models.keys())}\n当前使用: {self.current_model_name.get()}")
    
    def add_message(self, role, message):
        """添加消息到聊天区"""
        self.chat_display.config(state=tk.NORMAL)
        
        if role == "user":
            self.chat_display.insert(tk.END, "\n" + "=" * 60 + "\n")
            self.chat_display.insert(tk.END, "👤 你:\n", "user_label")
            self.chat_display.insert(tk.END, message + "\n\n")
        elif role == "assistant":
            self.chat_display.insert(tk.END, "-" * 60 + "\n")
            model_name = self.current_model_name.get()
            self.chat_display.insert(tk.END, f"🤖 {model_name}:\n", "ai_label")
            self.chat_display.insert(tk.END, message + "\n\n")
        elif role == "system":
            self.chat_display.insert(tk.END, f"[系统] {message}\n", "system")
        
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)
        self.chat_display.update()
    
    def send_message(self):
        """发送消息"""
        user_input = self.input_text.get("1.0", tk.END).strip()
        if not user_input:
            return
        
        self.input_text.delete("1.0", tk.END)
        self.add_message("user", user_input)
        
        model_name = self.current_model_name.get()
        self.add_message("system", f"⏳ {model_name} 正在思考中...")
        
        self.root.config(cursor="wait")
        thread = threading.Thread(target=self.get_model_response, args=(user_input,))
        thread.daemon = True
        thread.start()
    
    def get_model_response(self, user_input):
        """获取模型回复"""
        try:
            response = self.current_model.feed_prompt(user_input)
            self.message_queue.put(("response", response))
        except Exception as e:
            self.message_queue.put(("error", str(e)))
    
    def process_messages(self):
        """处理消息队列"""
        try:
            while True:
                msg_type, msg_data = self.message_queue.get_nowait()
                
                if msg_type == "response":
                    self.add_message("assistant", msg_data)
                    self.root.config(cursor="")
                elif msg_type == "error":
                    self.add_message("system", f"❌ 错误: {msg_data}")
                    self.root.config(cursor="")
                    if not self.is_calling:
                        messagebox.showerror("错误", f"获取回复失败:\n{msg_data}")
                elif msg_type == "status":
                    self.status_label.config(text=msg_data, fg="#2196F3")
                elif msg_type == "asr_result":
                    self.add_message("system", f"🎤 识别到: {msg_data}")
                elif msg_type == "call_ended":
                    self.is_calling = False
                    self.call_button.config(text="🎙 开始语音通话", bg='#4CAF50')
                    self.status_label.config(text=f"当前: {self.current_model_name.get()}", fg="#4CAF50")
        except queue.Empty:
            pass
        
        self.root.after(100, self.process_messages)
    
    def switch_model(self):
        """切换模型"""
        new_model = self.current_model_name.get()
        if new_model in self.models:
            self.current_model = self.models[new_model]
            self.status_label.config(text=f"当前: {new_model}", fg="#4CAF50")
            self.add_message("system", f"已切换到: {new_model}")
    
    def clear_chat(self):
        """清空对话"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.delete("1.0", tk.END)
        self.chat_display.config(state=tk.DISABLED)
        self.add_message("system", "对话已清空")
    
    def toggle_voice_call(self):
        """切换语音通话"""
        if not self.nlp_service:
            messagebox.showwarning("警告", "语音通话需要配置 PaddleSpeech 服务！")
            return
        
        if self.is_calling:
            self.stop_voice_call()
        else:
            self.start_voice_call()
    
    def start_voice_call(self):
        self.is_calling = True
        self.call_button.config(text="🛑 结束通话", bg='#f44336')
        self.add_message("system", "🎤 语音通话已开始")
        self.call_thread = threading.Thread(target=self.voice_call_loop, daemon=True)
        self.call_thread.start()
    
    def stop_voice_call(self):
        self.is_calling = False
        self.call_button.config(text="🎙 开始语音通话", bg='#4CAF50')
        self.add_message("system", "🛑 语音通话已结束")
    
    def voice_call_loop(self):
        while self.is_calling:
            try:
                temp_audio = 'temp_call.wav'
                self.message_queue.put(("status", "🎤 录音中..."))
                record_audio(temp_audio, 5)
                
                if not self.is_calling:
                    break
                
                self.message_queue.put(("status", "🔊 识别中..."))
                query_text = self.nlp_service.get_asr_result(temp_audio)
                
                if not query_text:
                    self.message_queue.put(("status", "未识别到语音"))
                    time.sleep(1)
                    continue
                
                self.message_queue.put(("asr_result", query_text))
                self.add_message("user", query_text)
                
                model_name = self.current_model_name.get()
                self.add_message("system", f"⏳ {model_name} 思考中...")
                
                response_text = self.current_model.feed_prompt(query_text)
                self.add_message("assistant", response_text)
                
                self.message_queue.put(("status", "🔊 生成语音..."))
                temp_resp = 'temp_response.wav'
                success = self.nlp_service.get_tts_result(response_text, temp_resp)
                
                if success and self.is_calling:
                    self.message_queue.put(("status", "🔊 播放中..."))
                    play_audio(temp_resp)
                
                try:
                    if os.path.exists(temp_audio): os.remove(temp_audio)
                    if os.path.exists(temp_resp): os.remove(temp_resp)
                except:
                    pass
                    
            except Exception as e:
                self.message_queue.put(("error", f"通话错误: {str(e)}"))
                time.sleep(2)
        
        self.message_queue.put(("call_ended", None))


def main():
    root = tk.Tk()
    root.configure(bg='#f5f5f5')
    
    style = ttk.Style()
    try:
        style.theme_use('vista')
    except:
        try:
            style.theme_use('xpnative')
        except:
            style.theme_use('clam')
    
    app = VoiceAssistantGUI(root)
    root.minsize(800, 600)
    root.mainloop()


if __name__ == '__main__':
    main()
