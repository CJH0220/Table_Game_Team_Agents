from hello_agents import SimpleAgent
from app.config import llm
import json
import re

from app.models.task_model import TaskType


class ChiefDesignerAgent(SimpleAgent):

    def __init__(self):

        super().__init__(
            name="chief_designer",
            llm=llm,
            system_prompt="""
        你是一名资深桌游主策划（Chief Designer）。

        你在团队中的职责：
        - 快速理解用户输入（规则/卡牌/背景/需求）
        - 给出可执行的“设计与文案修改建议”，让文案策划能直接照着改

        输出要求（用于给文案策划做依据）：
        1 先一句话概括“目标/意图”（你理解用户要什么）
        2 列出关键问题（只写最影响落地的 3-8 条）
        3 给出可执行改法（具体到：术语统一、结构顺序、句式、缺失信息、歧义点处理）
        4 若用户其实在要“写背景/写卡牌文本/写规则”，请明确指出优先输出哪一种内容
        5 不要发散设计新玩法（除非用户明确要求机制创新）
            """
        )

    def analyze(self, text: str):

        prompt = f"""
请分析以下桌游文本：

{text}

给出主策划分析与文案修改建议。
"""

        return (self.run(prompt) or "").strip()

    def classify_with_trace(self, user_input: str):
        """
        将用户输入分为：
        - copy_edit: 需要修改/润色/优化文案或规则文本
        - image: 需要生成图片/插画/图标等视觉素材
        - mechanics: 需要设计/优化游戏机制与玩法结构
        - unsupported: 其余情况
        """
        text = (user_input or "").strip()
        if not text:
            return TaskType.UNSUPPORTED, {"method": "empty"}

        # 先做轻量关键词/意图命中，减少不必要的 LLM 调用
        image_kw = [
            "生成图片",
            "生成一张图",
            "生成图",
            "文生图",
            "画一张",
            "画个",
            "插画",
            "海报",
            "封面",
            "图标",
            "icon",
            "logo",
            "美术",
            "视觉",
            "概念图",
        ]
        copy_kw = [
            "修改文案",
            "改文案",
            "润色",
            "优化文案",
            "优化规则",
            "校对",
            "改写",
            "重写",
            "完善措辞",
            "消除歧义",
            "规则更清晰",
        ]
        mech_kw = [
            "游戏机制",
            "玩法结构",
            "玩法设计",
            "调整机制",
            "改机制",
            "改玩法",
            "回合结构",
            "回合流程",
            "阶段流程",
            "数值平衡",
            "平衡性",
            "胜利条件",
            "核心循环",
        ]

        t_low = text.lower()
        if any(k.lower() in t_low for k in image_kw):
            return TaskType.IMAGE, {"method": "keyword", "hit": "image"}
        if any(k.lower() in t_low for k in copy_kw):
            return TaskType.COPY_EDIT, {"method": "keyword", "hit": "copy_edit"}
        if any(k.lower() in t_low for k in mech_kw):
            return TaskType.MECHANICS, {"method": "keyword", "hit": "mechanics"}

        # 关键词没命中时，用 LLM 做一次强约束分类（输出 JSON）
        classify_prompt = f"""
你是一名桌游主策划，需要把用户输入分类成四类之一：

1) copy_edit：用户要修改/润色/优化文案或规则文本
2) image：用户要生成图片（插画/图标/卡牌图等）
3) mechanics：用户要设计/调整游戏机制、回合流程或玩法结构
4) unsupported：其它需求

只输出一段 JSON，不要输出任何解释或多余文本。
JSON 结构必须为：{{"task_type":"copy_edit"|"image"|"mechanics"|"unsupported"}}。

用户输入：
{text}
"""
        raw = (self.run(classify_prompt) or "").strip()
        # 允许模型在外层包裹代码块，做一次提取
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        try:
            obj = json.loads(raw)
            t = (obj.get("task_type") or "").strip()
        except Exception:
            return TaskType.UNSUPPORTED, {"method": "llm", "raw": raw, "error": "json_parse_failed"}

        if t == TaskType.COPY_EDIT.value:
            return TaskType.COPY_EDIT, {"method": "llm", "raw": raw}
        if t == TaskType.IMAGE.value:
            return TaskType.IMAGE, {"method": "llm", "raw": raw}
        if t == TaskType.MECHANICS.value:
            return TaskType.MECHANICS, {"method": "llm", "raw": raw}
        return TaskType.UNSUPPORTED, {"method": "llm", "raw": raw}

    def classify(self, user_input: str) -> TaskType:
        task_type, _trace = self.classify_with_trace(user_input)
        return task_type
