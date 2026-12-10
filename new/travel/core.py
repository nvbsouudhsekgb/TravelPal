import json

class Turn:
    def __init__(self, question, thought, action, args, observation):
        self.question = question
        self.thought = thought
        self.action = action
        self.args = args
        self.observation = observation

class Memory:
    def __init__(self):
        self.turns = []

    def add(self, question, thought, action, args, observation):
        turn = Turn(question, thought, action, args, observation)
        self.turns.append(turn)

    def last_for(self, question):
        for turn in reversed(self.turns):
            if turn.question == question:
                return turn
        return None

    def clear(self):
        self.turns = []

class ToolRegistry:
    def __init__(self):
        self.tools = {}

    def register(self, name, fn, desc):
        self.tools[name] = {"fn": fn, "desc": desc}

    def call(self, name, **args):
        if name not in self.tools:
            raise KeyError("未注册的工具：" + name)
        fn = self.tools[name]["fn"]
        return fn(**args)

    def describe(self):
        return [{"name": name, "desc": info["desc"]} for name, info in self.tools.items()]

class Agent:
    def __init__(self, llm, registry, memory=None):
        self.llm = llm
        self.registry = registry
        self.memory = memory if memory else Memory()
        self.last_trace = []

    def run(self, question, max_steps=6):
        trace = []
        for step in range(1, max_steps + 1):
            thought, action, args = self.llm.plan(question, self.memory, self.registry.describe())
            
            if action == "finish":
                if trace:
                    self.last_trace = trace
                return thought, trace
                
            try:
                observation = self.registry.call(action, **args)
            except Exception as e:
                observation = {"error": str(e)}
                
            obs_str = json.dumps(observation, ensure_ascii=False) if isinstance(observation, dict) else str(observation)
            
            try:
                final_obs = self.llm.summarize(question, obs_str, action, args)
            except Exception:
                final_obs = obs_str
                
            self.memory.add(question, thought, action, args, final_obs)
            
            trace.append({
                "step": step,
                "thought": thought,
                "action": action,
                "args": args,
                "observation": final_obs,
            })
            
        self.last_trace = trace
        return "抱歉，超过最大步数仍未得到答案。", trace

def format_trace(trace):
    if not trace: return "（暂无轨迹）"
    lines = []
    for item in trace:
        lines.append(f"步骤 {item.get('step', '?')}:")
        lines.append(f"  思考: {item.get('thought', '')}")
        lines.append(f"  动作: {item.get('action', '')} 参数: {item.get('args', {})}")
        lines.append(f"  观察: {str(item.get('observation', ''))[:220]}")
    return "\n".join(lines)