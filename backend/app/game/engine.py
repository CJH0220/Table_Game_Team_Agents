"""
揭幕战 - 游戏引擎
双人对战博弈猜拳：骑兵>弓兵，弓兵>枪兵，枪兵>骑兵；同类型等级高者胜。
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import List, Literal, Optional, Tuple

Role = Literal["cavalry", "archer", "pikeman"]  # 骑兵 弓兵 枪兵
ROLE_NAMES = {"cavalry": "骑兵", "archer": "弓兵", "pikeman": "枪兵"}


@dataclass(frozen=True)
class Card:
    role: Role
    level: int  # 1, 2, 3

    def __str__(self) -> str:
        return f"{ROLE_NAMES[self.role]}{self.level}"

    def to_display(self) -> str:
        return str(self)


def make_deck() -> List[Card]:
    """60张：三类各20张，1级10张、2级5张、3级5张。"""
    deck: List[Card] = []
    for role in ("cavalry", "archer", "pikeman"):
        for level in (1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3):
            deck.append(Card(role=role, level=level))
    assert len(deck) == 60
    random.shuffle(deck)
    return deck


def battle(card_a: Card, card_b: Card) -> Literal["win_a", "win_b", "draw"]:
    """骑兵>弓兵，弓兵>枪兵，枪兵>骑兵；同类型等级高者胜；平局无事发生。"""
    if card_a.role == card_b.role:
        if card_a.level > card_b.level:
            return "win_a"
        if card_b.level > card_a.level:
            return "win_b"
        return "draw"
    # 克制: cavalry beats archer, archer beats pikeman, pikeman beats cavalry
    beats = {
        ("cavalry", "archer"): "win_a",
        ("archer", "cavalry"): "win_b",
        ("archer", "pikeman"): "win_a",
        ("pikeman", "archer"): "win_b",
        ("pikeman", "cavalry"): "win_a",
        ("cavalry", "pikeman"): "win_b",
    }
    return beats.get((card_a.role, card_b.role), "draw")


@dataclass
class PlayerState:
    player_id: str
    hp: int
    hand: List[Card] = field(default_factory=list)
    max_hand: int = 5

    def hand_display(self) -> List[str]:
        return [str(c) for c in self.hand]


@dataclass
class GameState:
    """当前对局状态。"""
    deck: List[Card]
    discard: List[Card]
    players: List[PlayerState]  # [P0, P1]
    round_index: int = 0
    phase: str = "idle"  # idle, draw, show, play, battle, discard, end_turn, game_over
    winner_index: Optional[int] = None  # 0 or 1, None 表示未结束

    def player(self, index: int) -> PlayerState:
        return self.players[index]

    def opponent_index(self, index: int) -> int:
        return 1 - index

    def draw_cards(self, count: int) -> List[Card]:
        """从牌库抽 count 张，不足时洗入弃牌堆。返回实际抽到的牌。"""
        drawn: List[Card] = []
        for _ in range(count):
            if not self.deck:
                random.shuffle(self.discard)
                self.deck.extend(self.discard)
                self.discard.clear()
            if self.deck:
                drawn.append(self.deck.pop())
        return drawn

    def add_to_hand(self, player_index: int, cards: List[Card]) -> None:
        for c in cards:
            self.players[player_index].hand.append(c)

    def remove_from_hand(self, player_index: int, card: Card) -> Optional[Card]:
        hand = self.players[player_index].hand
        for i, c in enumerate(hand):
            if c.role == card.role and c.level == card.level:
                return hand.pop(i)
        return None

    def discard_card(self, card: Card) -> None:
        self.discard.append(card)

    def damage(self, player_index: int) -> None:
        self.players[player_index].hp = max(0, self.players[player_index].hp - 1)


def parse_card(s: str) -> Optional[Card]:
    """从「骑兵1」「弓兵2」「枪兵3」解析。"""
    s = (s or "").strip()
    name_to_role = {"骑兵": "cavalry", "弓兵": "archer", "枪兵": "pikeman"}
    for name, role in name_to_role.items():
        if s.startswith(name) and len(s) > len(name):
            try:
                level = int(s[len(name):].strip())
                if level in (1, 2, 3):
                    return Card(role=role, level=level)
            except ValueError:
                pass
    return None


def find_card_in_hand(hand: List[Card], card: Card) -> Optional[Card]:
    for c in hand:
        if c.role == card.role and c.level == card.level:
            return c
    return None
