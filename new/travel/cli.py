"""命令行入口：启动智能体，读用户输入，打印答案和轨迹。

启动命令：python -m day1.cli

本文件从三个地方拿东西：
    core.py    里的 Agent / Memory / ToolRegistry  → 内核
    planner.py 里的 build_planner                  → 大脑
    tools.py   里的 register_builtin_tools         → 工具
build_agent() 把它们装成一台智能体，main() 负责和用户对话。
"""

from.core import Memory,ToolRegistry,Agent,format_trace
from.tools import register_builtin_tools
from.llm import build_llm
def build_agent():
    """把三个部分装成一个智能体。"""
    registry = ToolRegistry()
    register_builtin_tools(registry)
    llm = build_llm()
    memory = Memory()
    return Agent(llm, registry,memory)

def main():
    agent = build_agent()
    print("TravelPal 旅行助手已启动（数据来自 MySQL db3）。")
    print("输入 exit 退出，输入 trace 查看轨迹，输入 clear 清空记忆。")
    while True:
        question = input("\n你：").strip()
        if not question:
            continue
        if question == "exit":
            print("再见！")
            break
        if question == "clear":
            agent.memory.clear()
            print("记忆已清空。")
            continue
        if question == "trace":
            if agent.last_trace:
                print(format_trace(agent.last_trace))
            else:
                print("上一轮没有工具调用。")
            continue
        answer, _ = agent.run(question)
        print("TravelPal：" + answer)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    # 让「python travelpal/cli.py」也能找到同级的 db_config
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    main()