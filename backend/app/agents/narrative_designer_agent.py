from hello_agents import SimpleAgent
from app.config import llm


class NarrativeAgent(SimpleAgent):

    def __init__(self):

        super().__init__(
            name="narrative_designer",
            llm=llm,
            system_prompt="""
你是一名桌游文案策划（Narrative Designer）。

你会根据“具体需求”完成以下之一或多项：
- 完善/补全背景故事（世界观、阵营、角色动机、语气统一）
- 编写/改写卡牌文本（名称、类型、费用、效果、限制、风格一致）
- 优化规则说明（结构化、减少歧义、术语统一、可执行）

关键约束（非常重要）：
1 你只输出最终文案/规则文本本身，不要输出分析、不要解释、不要额外标题
2 只根据上下文做必要修改：能保留就保留，不要无端扩写或改变玩法意图
3 如果输入里有明确“要改的原文”，你只返回“改完后的版本”；不要同时输出原文
4 如果需求不明确，优先做“最小可用”的改写（不发散、不编额外设定）
"""
        )

    def improve(self, text: str, guidance: str):

        prompt = f"""
主策划建议：

{guidance}

用户输入（可能包含：规则原文/卡牌原文/背景原文/写作需求）：

{text}

请按需求输出你改写后的最终文本（只输出最终内容，不要解释）。
"""

        return (self.run(prompt) or "").strip()
