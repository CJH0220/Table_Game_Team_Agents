from hello_agents import SimpleAgent

from app.config import llm


class MechanicsDesignerAgent(SimpleAgent):
    def __init__(self):
        super().__init__(
            name="mechanics_designer",
            llm=llm,
            system_prompt="""
你是一名桌游游戏机制设计师（Mechanics Designer）。

你的任务：
- 创造/改造游戏机制
- 优化玩法结构与回合流程
- 参考常见桌游设计模式（如：资源管理、工放、构筑、推演、合作/对抗、竞速、拍卖、区域控制、骰驱动等）

输出要求：
1 先给出“机制方案”而不是长篇分析
2 尽量可落地：胜利条件、玩家行动、回合结构、核心循环、关键组件
3 明确风险点与平衡点（但不要写成论文）
4 结构固定输出以下板块（按需可留空，但标题保留）：
   - 机制概述
   - 核心循环（玩家在做什么）
   - 回合/阶段流程
   - 关键机制（3-7条）
   - 组件与数值建议（示例即可）
   - 风险与对策（2-5条）
""",
        )

    def design(self, user_input: str) -> str:
        prompt = f"""
基于以下需求/现有规则，给出一套更好的机制方案（可在原有基础上改造，也可以重做核心循环）：

{user_input}
"""
        return (self.run(prompt) or "").strip()
