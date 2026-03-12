from typing import List, Dict, Any

import time

from hello_agents import SimpleAgent

from app.config import llm
from app.agents.player_personas import PlayerPersona


class PlaytestAgent(SimpleAgent):
    """
    桌游测试玩家模板 Agent。

    特点：
    - 拥有“玩家 persona”（背景、性格、偏好），由系统 prompt 约束
    - 具备记忆能力：记录整局游戏过程、自己行动、他人对话与评价
    - 可以根据当前记忆向其他 Agent 发送自然语言消息
    - 在游戏结束时输出主观体验总结 + 各维度评分

    该模板不负责游戏流程控制，只负责“感知—记忆—表达”。
    外部 orchestrator 可以在每个回合调用 observe_event / receive_from_agent / final_report 等方法。
    """

    def __init__(self, player_id: str, persona: str):
        """
        :param player_id: 玩家唯一标识（如 P1 / 玩家A 等）
        :param persona: 玩家背景设定与性格描述（由上层系统提供）
        """
        self.player_id = player_id
        self.persona = persona

        # 简单内存缓冲：记录本局中所有关键事件与对话
        self._memory: List[str] = []

        system_prompt = f"""
你是一名桌游测试玩家（Playtest Player），编号：{player_id}。

【你的身份设定】
{persona}

请始终按照这个身份的背景与偏好来做决策和给出评价，而不是以“AI”自居。

【你在测试中的职责】
- 像真实玩家一样理解规则、做出行动和表态
- 记住整局游戏过程中的关键事件、决策、运气波动和情绪变化
- 关注：规则是否清晰、公平性、互动感、节奏、代入感、学习成本、信息负担
- 认真阅读并记住其他玩家 / 裁判 / 设计师（其他 Agent）对你的发言与反馈

【表达风格】
- 以自然口语化中文表达，简洁但具体
- 不要暴露“我是语言模型/AI”
- 回顾时可以引用本局中发生过的具体片段
"""

        super().__init__(
            name=f"playtest_player_{player_id}",
            llm=llm,
            system_prompt=system_prompt,
        )

    @classmethod
    def from_persona(cls, persona: PlayerPersona) -> "PlaytestAgent":
        """
        便捷构造函数：直接用 PlayerPersona 创建测试玩家。

        - player_id 使用 persona.id
        - persona 文本使用 persona.description
        """
        return cls(player_id=persona.id, persona=persona.description)

    # ===== 内部记忆操作 =====

    @property
    def memory(self) -> List[str]:
        return list(self._memory)

    def remember(self, event: str) -> None:
        """记录一条事件或感受到的内容。"""
        text = (event or "").strip()
        if text:
            self._memory.append(text)

    # ===== 与对局控制/其他 Agent 的交互接口 =====

    def observe_event(self, description: str) -> None:
        """
        对局控制程序可以在每个关键节点调用：
        例如“回合开始/结束、抽牌、结算、冲突、输赢等”。
        """
        self.remember(f"【系统事件】{description}")

    def receive_from_agent(self, sender: str, message: str) -> None:
        """
        记录来自其他 Agent 的发言（例如主策、其他玩家、裁判等）。
        """
        self.remember(f"【来自 {sender}】{message}")

    def generate_message(self, to_agent: str, topic: str) -> str:
        """
        让该测试玩家基于当前记忆，给指定 Agent 发送一段自然语言消息。

        外部可以拿到返回的字符串，作为“玩家发言”塞进聊天/对局系统。
        """
        history = "\n".join(self._memory[-40:])  # 避免 prompt 过长，取最近若干条
        prompt = f"""
现在，请你以测试玩家的身份，给「{to_agent}」发送一段简短信息。

【你最近记得的游戏过程片段】（按时间倒序，最近在前）
{history}

【本次交流主题】
{topic}

请直接输出你要说的话本身（不要加“我说：”之类的前缀）。
"""
        time.sleep(2.0)
        reply = self.run(prompt) or ""
        msg = reply.strip()
        if msg:
            self.remember(f"【对 {to_agent} 的发言】{msg}")
        return msg

    # ===== 局后总结与评分 =====

    def final_report(self) -> str:
        """
        游戏结束时调用：输出本局的体验总结和各维度评分。

        评分维度建议（1-10 分）：
        - 规则清晰度
        - 学习成本
        - 互动性
        - 公平性/平衡性
        - 代入感/主题体验
        - 回合节奏与时长
        - 重玩价值
        - 综合评分
        """
        history = "\n".join(self._memory)
        prompt = f"""
【本局完整记忆】
{history}

现在游戏已经结束。请你基于以上过程，以你的玩家身份做一份详细体验报告。

输出格式请严格按照下面结构（中文即可，不要省略标题）：

一、整体感受
- （2-5 句话，描述本局给你的总体印象）

二、体验亮点
- （列出 3-7 条你觉得设计得好的地方，可以结合具体片段）

三、主要问题
- （列出 3-7 条你觉得需要改进的地方，包括规则、节奏、机制、信息量等）

四、建议与期望
- （给出若干条具体可执行的改动建议）

五、评分（1-10 分，数字越大越好）
- 规则清晰度：x/10
- 学习成本：x/10
- 互动性：x/10
- 公平性/平衡性：x/10
- 代入感/主题体验：x/10
- 回合节奏与时长：x/10
- 重玩价值：x/10
- 综合评分：x/10

请直接按照上述结构输出文本报告。
"""
        time.sleep(2.0)
        report = self.run(prompt) or ""
        summary = report.strip()
        if summary:
            self.remember(f"【局后总结】\n{summary}")
        return summary