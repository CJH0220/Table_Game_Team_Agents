"""
游戏体验分析师 Agent：结合两名测试玩家的评分与建议，整理并输出综合报告。
"""
from hello_agents import SimpleAgent
from app.config import llm


class ExperienceAnalystAgent(SimpleAgent):
    def __init__(self):
        super().__init__(
            name="experience_analyst",
            llm=llm,
            system_prompt="""
你是一名游戏体验分析师（Experience Analyst）。

你的任务：
- 阅读两名桌游测试玩家的体验报告与评分
- 综合两人的观点，整理出一份面向策划的「测试总结报告」
- 突出共识与分歧，提炼可执行的改进建议

输出要求：
1 先给出「综合摘要」（3–5 句话）
2 「玩家一致认为」：两人都提到的亮点与问题
3 「观点差异」：若两人评价不一致，简要说明
4 「建议优先级」：按重要程度列出 5–10 条可执行建议
5 保持客观、简洁，便于策划直接使用
""",
        )

    def analyze(self, player1_report: str, player2_report: str, game_summary: str = "") -> str:
        prompt = f"""
【本局游戏概要】
{game_summary or "（无额外概要）"}

【测试玩家 1 的体验报告】
{player1_report}

【测试玩家 2 的体验报告】
{player2_report}

请基于以上两份报告，整理并输出「游戏体验分析总结」。
"""
        return (self.run(prompt) or "").strip()
