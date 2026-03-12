"""
程序式裁判：不调用 LLM，只根据引擎状态生成每回合/每步的汇报文本。
"""
from __future__ import annotations

from typing import Any, Dict, List

from app.game.engine import (
    Card,
    GameState,
    PlayerState,
    battle,
    make_deck,
    ROLE_NAMES,
)


class Referee:
    """揭幕战裁判：维护对局状态，每步返回可展示的回合情况。"""

    RULES_TEXT = """
【揭幕战】规则摘要
- 人数：2人。每人起始5点血量，将对方血量减至0即获胜。
- 兵马牌：骑兵/弓兵/枪兵，等级1/2/3。骑兵>弓兵，弓兵>枪兵，枪兵>骑兵；同类型等级高者胜；平局无事发生。
- 每人手牌上限5张。每回合：抽2张→选1张展示给对手→从手牌选1张出战→结算（败方-1血），用过的牌进弃牌堆。牌库空时弃牌堆洗回牌库。
"""

    def __init__(self, player_ids: List[str]):
        assert len(player_ids) == 2
        self.player_ids = player_ids
        self.state = GameState(
            deck=make_deck(),
            discard=[],
            players=[
                PlayerState(player_id=player_ids[0], hp=5),
                PlayerState(player_id=player_ids[1], hp=5),
            ],
            round_index=0,
            phase="idle",
        )

    def get_rules(self) -> str:
        return self.RULES_TEXT.strip()

    def report_game_start(self) -> Dict[str, Any]:
        self.state.phase = "game_start"
        return {
            "kind": "game_start",
            "message": f"游戏开始。{self.player_ids[0]} vs {self.player_ids[1]}，双方各5点血量。",
            "hp": [self.state.players[0].hp, self.state.players[1].hp],
        }

    def start_round(self) -> Dict[str, Any]:
        self.state.phase = "draw"
        self.state.round_index += 1
        return {
            "kind": "round_start",
            "round": self.state.round_index,
            "message": f"第{self.state.round_index}回合开始。",
            "hp": [self.state.players[0].hp, self.state.players[1].hp],
            "deck_count": len(self.state.deck),
            "discard_count": len(self.state.discard),
        }

    def report_draw(self, player_index: int, drawn: List[Card]) -> Dict[str, Any]:
        return {
            "kind": "draw",
            "player_index": player_index,
            "player_id": self.player_ids[player_index],
            "drawn": [str(c) for c in drawn],
            "message": f"{self.player_ids[player_index]} 抽取了2张牌：{', '.join(str(c) for c in drawn)}。",
        }

    def report_show(self, player_index: int, shown: Card) -> Dict[str, Any]:
        opp = self.state.opponent_index(player_index)
        return {
            "kind": "show",
            "player_index": player_index,
            "player_id": self.player_ids[player_index],
            "opponent_id": self.player_ids[opp],
            "shown_card": str(shown),
            "message": f"{self.player_ids[player_index]} 向 {self.player_ids[opp]} 展示了 {shown}。",
        }

    def report_play(self, player_index: int, card: Card) -> Dict[str, Any]:
        return {
            "kind": "play",
            "player_index": player_index,
            "player_id": self.player_ids[player_index],
            "card": str(card),
            "message": f"{self.player_ids[player_index]} 出牌：{card}。",
        }

    def report_battle(
        self,
        card0: Card,
        card1: Card,
        result: str,
        loser_index: Optional[int],
    ) -> Dict[str, Any]:
        if result == "draw":
            msg = f"双方出牌 {card0} vs {card1}，平局；双方血量变化均为 0，无伤亡。"
        else:
            lid = loser_index if loser_index is not None else -1
            h0, h1 = self.state.players[0].hp, self.state.players[1].hp
            msg = f"双方出牌 {card0} vs {card1}，{self.player_ids[lid]} 落败，血量 -1。当前血量：{self.player_ids[0]} {h0} / {self.player_ids[1]} {h1}。"
        return {
            "kind": "battle",
            "card0": str(card0),
            "card1": str(card1),
            "result": result,
            "loser_index": loser_index,
            "message": msg,
            "hp": [self.state.players[0].hp, self.state.players[1].hp],
        }

    def report_discard(self, player_index: int, card: Card) -> Dict[str, Any]:
        return {
            "kind": "discard",
            "player_index": player_index,
            "player_id": self.player_ids[player_index],
            "card": str(card),
            "message": f"{self.player_ids[player_index]} 弃置手牌：{card}。",
        }

    def report_round_end(self) -> Dict[str, Any]:
        self.state.phase = "idle"
        return {
            "kind": "round_end",
            "round": self.state.round_index,
            "message": f"第{self.state.round_index}回合结束。",
            "hp": [self.state.players[0].hp, self.state.players[1].hp],
        }

    def report_game_over(self, winner_index: int) -> Dict[str, Any]:
        self.state.phase = "game_over"
        self.state.winner_index = winner_index
        return {
            "kind": "game_over",
            "winner_index": winner_index,
            "winner_id": self.player_ids[winner_index],
            "message": f"游戏结束，{self.player_ids[winner_index]} 获胜。",
            "hp": [self.state.players[0].hp, self.state.players[1].hp],
        }

    # ---------- 执行动作（由 orchestrator 调用的接口）----------

    def do_draw(self, player_index: int) -> List[Card]:
        """该玩家抽2张，加入手牌。返回抽到的牌。"""
        drawn = self.state.draw_cards(2)
        self.state.add_to_hand(player_index, drawn)
        return drawn

    def do_show_and_remove_from_draw(self, player_index: int, chosen_from_drawn: Card) -> None:
        """从本回合抽到的2张里选1张展示（不加入手牌），另一张加入手牌。chosen_from_drawn 为展示的那张。"""
        # 引擎里我们约定：抽到的2张先临时持有，这里由 orchestrator 传入「展示哪张」；
        # 实际实现：orchestrator 先 draw 得到2张，让玩家选1张展示，展示的进 discard，另1张进手牌。
        pass  # 见 orchestrator：抽2张后玩家选 show 哪张，show 的弃掉或仅展示不弃？规则是「选择其中一张展示给对方」，未说展示的牌是否弃置。按常理展示的牌只是给对方看，通常仍入手牌或弃置。重读规则：「抽取两张兵马牌并选择这两张中的其中一张展示给对方，并从手牌里选择1张进行战斗」——所以是抽2张，选1张展示（不参与战斗），另1张入手牌；然后从手牌（含刚进的1张）选1张出战。所以「展示」的那张牌：若规则是展示后弃置，则弃置；若展示后仍保留，则进手牌。为简单起见我们做成：抽2张，选1张「展示」给对手看（仅信息），2张都进手牌；然后若手牌>5则需弃1张；再选1张出战。这样手牌会多1张（抽2加手，最多弃1，所以最多+1）。再读：「每名玩家手中最多持有5张」——所以抽2后可能手牌会超，需要先弃到5张再选展示？还是先展示再入手？顺序应为：抽2→选1展示（展示的这张不入手？还是两张都入手？）→从手牌选1张出战。若两张都入手，则抽2后手牌+2，可能>5，所以需要「若手牌到达上限，选择自己其中一张手牌弃置」在抽牌后、出牌前。所以流程：抽2张→选1张展示给对方（我们设定展示的那张不加入手牌，直接弃置或视为「已展示」；另一张入手牌）→若手牌>5则弃1张→选1张出战。这样每回合手牌净变化：+1（只进1张）或+2再-1（若原来已满则+2-1=+1）。为简单：抽2张，选1张仅作「展示」不入手（即展示的弃掉），另1张入手；然后若手牌>5弃1；再选1张出战。实现：draw 2 → player 选 show 哪张 → 展示的 discard，另一张 add_to_hand → 若 hand>5 则 player 选弃1张 → 双方都选完出战的牌 → battle → 出的牌 discard。
        # 上面逻辑在 orchestrator 里做，referee 只负责 report。执行动作在 orchestrator 里调 state 的方法。
        pass

    def do_play_and_battle(
        self, card0: Card, card1: Card
    ) -> str:
        """双方已出牌，结算战斗，扣血，牌进弃牌堆。返回 win_a / win_b / draw。"""
        res = battle(card0, card1)
        self.state.discard.append(card0)
        self.state.discard.append(card1)
        if res == "win_a":
            self.state.damage(1)
        elif res == "win_b":
            self.state.damage(0)
        return res

    def remove_from_hand_and_discard(self, player_index: int, card: Card) -> bool:
        """从玩家手牌移除并进入弃牌堆。"""
        c = self.state.remove_from_hand(player_index, card)
        if c is not None:
            self.state.discard_card(c)
            return True
        return False
