import streamlit as st
import sys
import os
import time

# ================= 0. 路径配置 =================
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from new.travel.core import Agent, ToolRegistry
from new.travel.llm import build_llm
from new.travel.tools import register_builtin_tools

# ================= 1. 极致梦幻粉色 CSS =================
st.set_page_config(page_title="TravelPal AI", page_icon="🌸", layout="wide")

st.markdown("""
<style>
    /* 隐藏默认元素 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* 全局字体与背景：樱花渐变粉 */
    html, body, [class*="css"] {
        font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif;
    }
    .stApp {
        /* 柔和的粉白渐变背景 */
        background: linear-gradient(135deg, #FFF0F5 0%, #FFE4E1 50%, #F8E8EE 100%);
        color: #5D4037; /* 字体用深紫灰色，保证对比度能看清 */
    }
    
    /* 侧边栏：半透明粉色毛玻璃 */
    [data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.6) !important;
        backdrop-filter: blur(15px);
        border-right: 1px solid rgba(255, 182, 193, 0.5);
    }
    
    /* 聊天气泡美化 */
    [data-testid="stChatMessage"] {
        background: rgba(255, 255, 255, 0.8) !important;
        border: 1px solid #FFB6C1;
        border-radius: 20px;
        padding: 1.2rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 15px rgba(255, 182, 193, 0.2);
        animation: fadeIn 0.5s ease-in-out;
    }
    
    /* 用户气泡：亮粉色 */
    [data-testid="stChatMessage-user"] {
        background: linear-gradient(135deg, #FFB6C1 0%, #FFC0CB 100%) !important;
        border: none;
        color: white;
    }
    
    /* 用户气泡里面的字体颜色 */
    [data-testid="stChatMessage-user"] p {
        color: white !important;
        font-weight: bold;
    }

    /* 按钮美化：粉色渐变+悬浮动效 */
    .stButton > button {
        background: linear-gradient(135deg, #FF69B4 0%, #FFB6C1 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.6rem 1.2rem;
        font-weight: bold;
        font-size: 1rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(255, 105, 180, 0.3);
        width: 100%;
    }
    .stButton > button:hover {
        transform: translateY(-3px);
        box-shadow: 0 6px 20px rgba(255, 105, 180, 0.5);
        background: linear-gradient(135deg, #FF1493 0%, #FF69B4 100%);
    }

    /* 渐变文字标题 */
    .gradient-text {
        background: -webkit-linear-gradient(45deg, #FF1493, #FF69B4, #FFB6C1);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 3rem;
        font-weight: 900;
        margin-bottom: 0;
        text-shadow: 2px 2px 4px rgba(255, 182, 193, 0.3);
    }
    
    /* 输入框美化：粉色边框 */
    [data-testid="stChatInput"] {
        border-radius: 25px !important;
        background: white !important;
        border: 2px solid #FFB6C1 !important;
        box-shadow: 0 0 10px rgba(255, 182, 193, 0.3);
    }
    
    /* 强调文字变成粉紫色 */
    .stMarkdown strong {
        color: #FF1493;
    }
    
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
</style>
""", unsafe_allow_html=True)

# ================= 2. 头部设计 =================
st.markdown("<h1 class='gradient-text'>🌸 TravelPal AI</h1>", unsafe_allow_html=True)
st.markdown("<p style='color: #FF69B4; font-size: 1.1rem; font-weight: bold; margin-bottom: 2rem;'>基于 Agent 架构与本地知识库的智能旅行规划系统</p >", unsafe_allow_html=True)

# ================= 3. 侧边栏高级控制 =================
with st.sidebar:
    st.markdown("### 🎀 控制中心")
    st.markdown("<p style='color:#FF69B4; font-size: 0.9rem; font-weight: bold;'>点击下方标签快速体验核心功能</p >", unsafe_allow_html=True)
    
    quick_q1 = st.button("✈️ 昆明3天800元行程")
    quick_q2 = st.button("🌤️ 昆明天气查询")
    quick_q3 = st.button("🏛️ 长沙景点推荐")
    quick_q4 = st.button("🚕 长沙飞昆明航班")
    
    st.divider()
    
    st.markdown("### 📊 系统状态")
    st.success("🟢 **数据源**: 本地离线包加载成功")
    st.success("🟢 **Agent 核心**: ReAct 模式运行中")
    st.success("🟢 **可用工具**: 天气、航班、景点、规划")
    
    st.divider()
    if st.button("🗑️ 清空对话记录"):
        st.session_state.messages = []
        if 'agent' in st.session_state:
            st.session_state.agent.memory.clear()
        st.rerun()

# ================= 4. 初始化 =================
@st.cache_resource
def get_agent():
    registry = ToolRegistry()
    register_builtin_tools(registry)
    llm = build_llm()
    return Agent(llm, registry)

if 'agent' not in st.session_state:
    st.session_state.agent = get_agent()

if "messages" not in st.session_state:
    st.session_state.messages = []

# ================= 5. 历史记录渲染 =================
chat_container = st.container(height=600)
with chat_container:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

# ================= 6. 交互逻辑 =================
prompt = None
if quick_q1: prompt = "昆明3天800元喜欢风景"
elif quick_q2: prompt = "昆明天气"
elif quick_q3: prompt = "长沙的景点"
elif quick_q4: prompt = "长沙飞昆明"

user_input = st.chat_input("输入你的旅行计划 (例如：杭州3天600元)...")
if user_input:
    prompt = user_input

if prompt:
    # 记录用户输入
    st.session_state.messages.append({"role": "user", "content": prompt})
    with chat_container:
        with st.chat_message("user"):
            st.markdown(prompt)

    # AI 回答
    with chat_container:
        with st.chat_message("assistant"):
            with st.spinner("🌸 TravelPal 正在为你规划..."):
                try:
                    answer, trace = st.session_state.agent.run(prompt)
                    
                    # 高级打字机效果生成器
                    def stream_data(text):
                        for word in text:
                            yield word
                            time.sleep(0.02) 
                    
                    # 流式输出最终结果
                    final_text = st.write_stream(stream_data(answer))
                    
                    # 精美版 Trace 展示
                    if trace:
                        with st.expander("🔍 查看 Agent 内部思考链 (Trace)"):
                            for t in trace:
                                st.info(f"**Step {t.get('step')}** | 动作: `{t.get('action')}`")
                                st.caption(f"**思考:** {t.get('thought')}")
                                st.code(f"{t.get('observation')}", language="text")

                    # ================= 新增：行程地图可视化 =================
                    import pandas as pd
                    try:
                        # 读取带有经纬度的 CSV，注意路径是相对根目录的
                        df = pd.read_csv('new/data/attractions.csv')
                        # 过滤出有经纬度的行（没填坐标的不会画出来，防报错）
                        df_map = df.dropna(subset=['lat', 'lon'])
                        
                        # 如果用户问的是行程或景点，且有坐标数据，就画图
                        if ("行程" in prompt or "景点" in prompt) and not df_map.empty:
                            st.markdown("### 📍 为你标注的景点分布地图")
                            # st.map 自动识别 lat 和 lon 列
                            st.map(df_map, latitude='lat', longitude='lon', zoom=10)
                    except Exception as e:
                        # 如果因为网络波动或者文件没传完导致读取失败，静默跳过，不影响文字对话
                        pass 
                    # =======================================================
                                
                except Exception as e:
                    final_text = f"系统异常：{str(e)}"
                    st.error(final_text)

    # 记录 AI 输出
    st.session_state.messages.append({"role": "assistant", "content": final_text})
