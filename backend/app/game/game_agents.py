"""
游戏测试用 Agent 封装：让 PlaytestAgent 根据规则与当前状态做出可解析的决策。
"""
from __future__ import annotations

import re
import time
from typing import List, Optional, Tuple

from app.agents.playtest_agent import PlaytestAgent
from app.agents.player_personas import PlayerPersona
from app.game.engine import Card, parse_card, find_card_in_hand

RULES_FOR_AGENTS = (
    "【揭幕战】极简规则\n"
    "- 2人对战；双方起始5血；把对手打到0血即胜。\n"
    "- 牌：骑兵/弓兵/枪兵，等级1/2/3；同兵种比等级，数值高者胜。\n"
    "- 克制：骑克弓、弓克枪、枪克骑。\n"
    "- 平局：类型+等级完全相同 → 双方掉血0。\n"
    "- 非平局：败方掉血1，胜方不掉血。\n"
    "- 每回合抽2张并都入手；从抽到的两张里选1张展示（仅信息不弃）；若手牌>5则弃到≤5；再从手牌选1张出战。\n"
)


def _truncate(text: str, max_chars: int) -> str:
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[-max_chars:]


def _safe_agent_run(agent: PlaytestAgent, prompt: str) -> str:
    """
    处理 400 Range of input length：若超长，自动用更短 prompt 重试一次。
    """
    time.sleep(2.0)
    try:
        return (agent.run(prompt) or "").strip()
    except Exception as e:
        msg = str(e)
        if "Range of input length" in msg or "input length" in msg:
            # 二次降级：移除记忆与长解释要求，只保留关键信息 + 选择
            compact = _truncate(prompt, 1800)
            time.sleep(2.0)
            return (agent.run(compact) or "").strip()
        raise


def _cards_to_choices(cards: List[Card]) -> List[str]:
    return [str(c) for c in cards]


def _parse_index_choice(response: str, allowed: List[Card]) -> Optional[Card]:
    """
    优先从形如「选择: N」中解析编号，再映射到 allowed 列表。
    """
    if not response or not allowed:
        return None
    m = re.search(r"选择[:：]\s*(\d+)", response)
    if not m:
        return None
    try:
        idx = int(m.group(1)) - 1
    except ValueError:
        return None
    if 0 <= idx < len(allowed):
        return allowed[idx]
    return None


def _parse_card_from_response(response: str, allowed: List[Card]) -> Optional[Card]:
    """从 LLM 回复中解析出一张牌，必须在 allowed 中。"""
    if not response or not allowed:
        return None

    # 1) 优先按编号解析（选择: N）
    by_index = _parse_index_choice(response, allowed)
    if by_index is not None:
        return by_index

    # 2) 兼容旧格式：直接写牌名
    c = parse_card(response.strip())
    if c and find_card_in_hand(allowed, c):
        return find_card_in_hand(allowed, c)
    # 从回复中找「骑兵1」「弓兵2」等
    for pattern in [r"骑兵\s*[123]", r"弓兵\s*[123]", r"枪兵\s*[123]"]:
        m = re.search(pattern, response)
        if m:
            c = parse_card(m.group(0))
            if c and find_card_in_hand(allowed, c):
                return find_card_in_hand(allowed, c)
    for allowed_card in allowed:
        if str(allowed_card) in response:
            return allowed_card
    return None


def choose_one_from_drawn(
    agent: PlaytestAgent,
    drawn_cards: List[Card],
    opponent_id: str,
    memory_context: str,
    my_hp: int = 5,
    opponent_hp: int = 5,
) -> Tuple[Card, str]:
    """从抽到的2张中选1张展示给对手，2张都入手。返回 (展示的牌, 想法/回复)。"""
    choices = _cards_to_choices(drawn_cards)
    indexed = "\n".join(f"  {i+1}) {name}" for i, name in enumerate(choices))
    memory_context = _truncate(memory_context or "", 300)
    prompt = f"""
{RULES_FOR_AGENTS}

【关键信息】（只依据这些信息）
- 我方血量：{my_hp}；对手血量：{opponent_hp}
- 本回合抽到两张牌（都入手），请选择其中1张展示（编号1或2）：
{indexed}
- 近期记忆（可忽略）：{memory_context or '无'}

请用 1~2 句说清楚：我抽到哪两张、展示哪张更合适（只允许引用上面列表）。
提示：展示牌只是“给对手看的信息”，你本回合未必会打出它；你可以考虑用展示来误导对手对你手牌结构的判断。
最后一行输出：选择: N
"""
    raw = _safe_agent_run(agent, prompt)
    show_card = _parse_card_from_response(raw, drawn_cards)
    if show_card is None and drawn_cards:
        show_card = drawn_cards[0]
    thought = raw[:400] if raw else ""
    return (show_card or drawn_cards[0], thought)


def choose_one_to_play(
    agent: PlaytestAgent,
    hand: List[Card],
    opponent_shown: Optional[str],
    memory_context: str,
    my_hp: int = 5,
    opponent_hp: int = 5,
    opponent_played_this_game: Optional[List[str]] = None,
) -> Tuple[Card, str]:
    """从手牌选1张出战。opponent_shown 为对手本回合展示的牌；opponent_played_this_game 为对手本局已出过的牌名列表。"""
    opponent_played_this_game = opponent_played_this_game or []
    choices = _cards_to_choices(hand)
    indexed = "\n".join(f"  {i+1}) {name}" for i, name in enumerate(choices))
    opp_played_str = "、".join(opponent_played_this_game) if opponent_played_this_game else "（暂无）"
    memory_context = _truncate(memory_context or "", 300)
    prompt = f"""
{RULES_FOR_AGENTS}

【关键信息】（只依据这些信息，禁止编造牌）
- 我方血量：{my_hp}；对手血量：{opponent_hp}
- 我的手牌（只能从中选1张出战）：
{indexed}
- 对手本回合展示：{opponent_shown or '无'}
- 对手本局已出牌：{opp_played_str}
- 近期记忆（可忽略）：{memory_context or '无'}

请用 2~3 句说明：我手上有哪些牌、对手展示/出过什么、哪张更可能赢（按克制/等级）。
博弈提示（请在思考里体现）：对手展示的牌“未必就是他本回合会打出的牌”。你需要同时考虑两种可能：
1）对手真的会打出他展示的牌；
2）对手展示的是诱饵，他可能改打另一张更克制你的牌（尤其是他“展示但未打出的那张”，以及他以往回合出过的倾向）。
基于以上两种可能，选择一张更稳妥的出战牌（或说明你选择冒险博弈的理由）。
最后一行输出：选择: N
"""
    raw = _safe_agent_run(agent, prompt)
    play_card = _parse_card_from_response(raw, hand)
    if play_card is None and hand:
        play_card = hand[0]
    thought = raw[:400] if raw else ""
    return (play_card or hand[0], thought)


def choose_one_to_discard(
    agent: PlaytestAgent,
    hand: List[Card],
    memory_context: str,
    my_hp: int = 5,
    opponent_hp: int = 5,
) -> Tuple[Card, str]:
    """手牌超过5张时，选1张弃置。"""
    choices = _cards_to_choices(hand)
    indexed = "\n".join(f"  {i+1}) {name}" for i, name in enumerate(choices))
    memory_context = _truncate(memory_context or "", 250)
    prompt = f"""
{RULES_FOR_AGENTS}

【关键信息】
- 我方血量：{my_hp}；对手血量：{opponent_hp}
- 当前手牌 {len(hand)} 张（需弃1张至≤5，只能从列表选）：
{indexed}
- 近期记忆（可忽略）：{memory_context or '无'}

请用 1~2 句说明弃牌理由（只引用列表）。
最后一行输出：选择: N
"""
    raw = _safe_agent_run(agent, prompt)
    discard_card = _parse_card_from_response(raw, hand)
    if discard_card is None and hand:
        discard_card = hand[0]
    thought = raw[:400] if raw else ""
    return (discard_card or hand[0], thought)


def win_speech(agent: PlaytestAgent) -> str:
    """获胜感言。"""
    prompt = """
本局游戏你获胜了。请以你的测试玩家身份，用 2–4 句话发表简短的获胜感言（可带一点对规则或体验的感想）。
"""
    time.sleep(2.0)
    return (agent.run(prompt) or "").strip()[:300]


def interact_with_opponent(
    agent: PlaytestAgent,
    opponent_id: str,
    topic: str = "本局游戏体验",
) -> str:
    """与对手互动交流。"""
    time.sleep(2.0)
    return agent.generate_message(to_agent=opponent_id, topic=topic)
