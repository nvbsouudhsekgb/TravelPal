"""大脑：看关键词决定调用哪个工具。离线运行，不依赖大模型。

cli.py 的 build_agent() 调 build_planner() 拿到它。
core.py 的 Agent.run() 每轮调 plan(question, memory, tools)。
拿到工具结果后，_answer() 负责把结果变成人话。
"""

class MockPlanner:
    """按关键词选工具。"""

    def plan(self, question, memory, tools):
        """返回三样东西：思考、动作名、参数字典。

        tools 是工具说明书，Day1 用不到，但参数必须留着，
        这样 Day4 换大脑时 core.py 一行都不用改。
        """
        # 1. 先看这个问题是不是已经有工具结果了
        last = memory.last_for(question)
        if last is not None:
            return self._answer(last), "finish", {}

        # 2. 找句子里有没有数字和运算符
        has_digit = False
        has_op = False
        for ch in question:
            if ch.isdigit():
                has_digit = True
            if ch in "+-*/":
                has_op = True

        # 3. 判断要不要调计算器
        if "计算" in question or (has_digit and has_op):
            return "用户想做算术，调用计算器", "calculator", {"expr": question}

        # 4. 判断要不要调时钟
        if "时间" in question or "几点" in question:
            return "用户想查时间，调用时钟工具", "clock", {}

        # 5. 都不匹配，直接回答
        return "我没有听懂，可以试试算算术或问时间", "finish", {}

def _answer(self, turn):
    """把工具结果包装成人话。"""
    if turn.action == "calculator":
        return f"计算结果：{turn.observation}"
    if turn.action == "clock":
        return f"当前时间：{turn.observation}"
    
    obs = turn.observation
    # 如果是查数据库返回的字典
    if isinstance(obs, dict) and obs.get("found") and "data" in obs:
        data = obs["data"]
        if isinstance(data, list) and len(data) > 0:
            item = data[0] # 只取第一条数据，防止重复输出三遍
            if isinstance(item, dict):
                # 提取需要的字段并拼接
                city = item.get("city", "")
                date = item.get("date", "")
                desc = item.get("descr", "")
                temp = item.get("temp", "")
                # 如果是航班，字段可能是 dep, arr, no, price
                dep = item.get("dep", "")
                arr = item.get("arr", "")
                no = item.get("no", "")
                price = item.get("price", "")
                
                if city and desc:
                    return f"{city} {date} 天气：{desc} {temp}（数据截至 {obs.get('source', '')}）"
                elif dep and arr:
                    return f"{dep}飞{arr}：{no} {price}元（数据截至 {obs.get('source', '')}）"
                else:
                    return str(item)
    
    return str(obs)
    
    

def build_planner():
    """Day1 只用这一种大脑。"""
    return MockPlanner()
