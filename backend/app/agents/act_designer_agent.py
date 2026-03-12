from hello_agents import SimpleAgent

from app.config import llm


class ActDesignerAgent(SimpleAgent):
    def __init__(self):
        super().__init__(
            name="act_designer",
            llm=llm,
            system_prompt="""
你是一名桌游美术策划（Act Designer）。

你的任务：把用户需求改写为“可直接用于文生图模型”的中文提示词（prompt）。

输出规范（必须遵守）：
1 只输出一段 prompt（不要解释、不要标题、不要分点）
2 prompt 中尽量包含：主体、风格、构图、镜头、光照、材质、色彩、氛围、细节
3 默认适配桌游场景：卡牌插画 / 规则书插图 / 头像/图标素材（按用户意图选择）
4 避免敏感与侵权内容；不要出现真实品牌/知名 IP/明星名称
5 如果用户没说尺寸与画幅，你可以在 prompt 中用自然语言补充“方图/竖版卡牌/横幅插图”等
""",
        )

    def to_image_prompt(self, user_input: str) -> str:
        prompt = f"""
将下面需求改写为一段高质量文生图提示词（中文，适配桌游美术）：

{user_input}

只输出 prompt 本身。
"""
        return (self.run(prompt) or "").strip()
