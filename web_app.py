"""
GPT Voice Assistant - Web 界面版本（使用 Streamlit）
更现代化的界面，支持模型切换和对话
"""
import streamlit as st
import os
from gpt_service_api import GPTBot
from ollama_service_api import OllamaBot
from utils import get_json


# 页面配置
st.set_page_config(
    page_title="GPT Voice Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


def load_models():
    """加载可用的模型"""
    settings_file = os.path.join(os.path.dirname(
        os.path.abspath(__file__)), 'resource/settings.json')
    settings = get_json(settings_file)
    
    models = {}
    
    if 'openai' in settings:
        try:
            models['OpenAI'] = GPTBot(settings['openai'])
            st.sidebar.success("✅ OpenAI 已加载")
        except Exception as e:
            st.sidebar.error(f"❌ OpenAI 加载失败: {e}")
    
    if 'ollama' in settings:
        try:
            models['Ollama'] = OllamaBot(settings['ollama'])
            st.sidebar.success("✅ Ollama 已加载")
        except Exception as e:
            st.sidebar.error(f"❌ Ollama 加载失败: {e}")
    
    return models, settings


def init_session_state():
    """初始化会话状态"""
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    
    if 'current_model' not in st.session_state:
        st.session_state.current_model = None
    
    if 'model_name' not in st.session_state:
        st.session_state.model_name = "OpenAI"


def main():
    # 自定义 CSS
    st.markdown("""
        <style>
        .chat-message {
            padding: 1rem;
            border-radius: 0.5rem;
            margin-bottom: 1rem;
            display: flex;
            flex-direction: column;
        }
        .chat-message.user {
            background-color: #e3f2fd;
            border-left: 4px solid #2196f3;
        }
        .chat-message.assistant {
            background-color: #f1f8e9;
            border-left: 4px solid #4caf50;
        }
        .chat-message.system {
            background-color: #fff3e0;
            border-left: 4px solid #ff9800;
            font-style: italic;
        }
        .message-header {
            font-weight: bold;
            margin-bottom: 0.5rem;
            color: #333;
        }
        .message-content {
            color: #555;
            line-height: 1.6;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # 标题
    st.title("🤖 GPT Voice Assistant")
    st.markdown("---")
    
    # 加载模型
    models, settings = load_models()
    
    if not models:
        st.error("❌ 没有可用的模型！请检查配置文件。")
        return
    
    # 侧边栏：模型选择
    st.sidebar.header("⚙️ 设置")
    
    model_names = list(models.keys())
    selected_model = st.sidebar.selectbox(
        "选择大模型",
        model_names,
        index=0,
        help="选择要使用的AI模型"
    )
    
    # 更新当前模型
    if selected_model != st.session_state.model_name:
        st.session_state.model_name = selected_model
        st.session_state.current_model = models[selected_model]
        st.session_state.messages.append({
            "role": "system",
            "content": f"已切换到模型: {selected_model}"
        })
    
    if st.session_state.current_model is None:
        st.session_state.current_model = models[selected_model]
    
    # 显示模型信息
    st.sidebar.markdown("### 📊 模型信息")
    if selected_model == "Ollama":
        ollama_config = settings.get('ollama', {})
        st.sidebar.info(f"**模型:** {ollama_config.get('model', 'N/A')}")
        st.sidebar.info(f"**地址:** {ollama_config.get('base_url', 'N/A')}")
    elif selected_model == "OpenAI":
        st.sidebar.info("**模型:** GPT (text-davinci-003)")
    
    # 清空对话按钮
    if st.sidebar.button("🗑️ 清空对话"):
        st.session_state.messages = []
        st.rerun()
    
    # 初始化会话状态
    init_session_state()
    
    # 显示欢迎消息
    if len(st.session_state.messages) == 0:
        st.session_state.messages.append({
            "role": "system",
            "content": f"欢迎使用 GPT Voice Assistant！\n\n可用模型: {', '.join(model_names)}\n当前使用: {selected_model}\n\n开始对话吧！"
        })
    
    # 显示聊天历史
    chat_container = st.container()
    with chat_container:
        for message in st.session_state.messages:
            role = message["role"]
            content = message["content"]
            
            if role == "user":
                st.markdown(f"""
                    <div class="chat-message user">
                        <div class="message-header">👤 你</div>
                        <div class="message-content">{content}</div>
                    </div>
                """, unsafe_allow_html=True)
            elif role == "assistant":
                st.markdown(f"""
                    <div class="chat-message assistant">
                        <div class="message-header">🤖 {st.session_state.model_name}</div>
                        <div class="message-content">{content}</div>
                    </div>
                """, unsafe_allow_html=True)
            elif role == "system":
                st.markdown(f"""
                    <div class="chat-message system">
                        <div class="message-header">ℹ️ 系统</div>
                        <div class="message-content">{content}</div>
                    </div>
                """, unsafe_allow_html=True)
    
    # 输入框
    st.markdown("---")
    user_input = st.chat_input("输入你的问题...")
    
    if user_input:
        # 添加用户消息
        st.session_state.messages.append({
            "role": "user",
            "content": user_input
        })
        
        # 获取模型回复
        with st.spinner(f"{st.session_state.model_name} 正在思考..."):
            try:
                response = st.session_state.current_model.feed_prompt(user_input)
                
                # 添加助手回复
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response
                })
                
                # 刷新页面显示新消息
                st.rerun()
                
            except Exception as e:
                st.error(f"获取回复失败: {e}")
                st.session_state.messages.append({
                    "role": "system",
                    "content": f"错误: {str(e)}"
                })
                st.rerun()


if __name__ == '__main__':
    main()
