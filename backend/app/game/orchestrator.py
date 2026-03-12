"""
游戏测试编排：运行「揭幕战」对局，两名 PlaytestAgent + 程序裁判 + 体验分析师，
每步写入 events 并落盘日志，支持流式展示。
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from app.agents.experience_analyst_agent import ExperienceAnalystAgent
from app.agents.playtest_agent import PlaytestAgent
from app.agents.player_personas import sample_personas
from app.game.engine import Card, battle, find_card_in_hand, parse_card
from app.game.referee import Referee
from app.game import game_agents


def _memory_context(agent: PlaytestAgent, max_lines: int = 6, max_chars: int = 600) -> str:
    """
    给 LLM 的短时记忆上下文必须严格控长，避免触发模型输入长度限制。
    """
    mem = agent.memory
    if not mem:
        return ""
    text = "\n".join(mem[-max_lines:])
    if len(text) > max_chars:
        return text[-max_chars:]
    return text


def _emit(
    session: Dict[str, Any],
    event: Dict[str, Any],
    event_callback: Optional[Callable[[Dict[str, Any]], None]],
) -> None:
    session["events"].append(event)
    if event_callback:
        event_callback(event)


def run_playtest(
    run_id: str,
    event_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> Dict[str, Any]:
    """
    运行一局揭幕战测试。两名玩家从 player_personas 随机抽取，带短时记忆与决策。
    每步写入 session["events"]，并调用 run_log_write（若提供）和 event_callback（若提供，用于流式推送）。
    """
    personas = sample_personas(2)
    if len(personas) < 2:
        raise ValueError("至少需要 2 个 player persona")
    p0_id, p1_id = personas[0].id, personas[1].id
    agent0 = PlaytestAgent.from_persona(personas[0])
    agent1 = PlaytestAgent.from_persona(personas[1])
    referee = Referee(player_ids=[p0_id, p1_id])
    analyst = ExperienceAnalystAgent()
    state = referee.state

    session: Dict[str, Any] = {
        "run_id": run_id,
        "player_ids": [p0_id, p1_id],
        "player_names": [personas[0].name, personas[1].name],
        "events": [],
        "referee": referee,
        "agents": [agent0, agent1],
        "analyst": analyst,
    }

    def emit(ev: Dict[str, Any]) -> None:
        _emit(session, ev, event_callback)

    # 游戏开始
    emit(referee.report_game_start())
    agent0.observe_event("游戏开始。你是 " + p0_id + "，对手是 " + p1_id + "。双方各5血。")
    agent1.observe_event("游戏开始。你是 " + p1_id + "，对手是 " + p0_id + "。双方各5血。")

    # 对手本局已出过的牌：opponent_played[pi] = 玩家 pi 的对手在本局中已打出的牌名列表
    session["opponent_played"] = [[], []]
    round_index = 0
    while state.winner_index is None:
        round_index += 1
        emit(referee.start_round())

        # 本回合双方展示的牌（给对方看的）
        shown_to_opponent: List[Optional[str]] = [None, None]
        # 本回合双方要出的牌（战斗用）
        play_choices: List[Optional[Card]] = [None, None]
        opponent_played: List[List[str]] = session["opponent_played"]

        for pi in (0, 1):
            drawn = state.draw_cards(2)
            if len(drawn) < 2:
                break
            emit(referee.report_draw(pi, drawn))
            # 抽到的 2 张牌都会加入手牌，展示只是公开信息，不会立即弃置
            state.add_to_hand(pi, drawn)

            agent = agent0 if pi == 0 else agent1
            opp_id = p1_id if pi == 0 else p0_id
            agent.observe_event(f"你抽到2张：{drawn[0]}、{drawn[1]}。请选1张展示给对手。")
            my_hp = state.players[pi].hp
            opp_hp = state.players[1 - pi].hp
            show_card, thought = game_agents.choose_one_from_drawn(
                agent, drawn, opp_id, _memory_context(agent),
                my_hp=my_hp, opponent_hp=opp_hp,
            )
            emit({
                "kind": "player_thought",
                "player_index": pi,
                "player_id": state.players[pi].player_id,
                "phase": "show",
                "thought": thought,
                "message": f"{state.players[pi].player_id} 的想法（展示选牌）：{thought[:100]}…" if len(thought) > 100 else f"{state.players[pi].player_id} 的想法：{thought}",
            })
            emit(referee.report_show(pi, show_card))
            shown_to_opponent[pi] = str(show_card)
            (agent1 if pi == 0 else agent0).observe_event(f"对手本回合展示：{show_card}。")

        # 手牌超过5则弃1张
        for pi in (0, 1):
            hand = state.players[pi].hand
            if len(hand) > 5:
                agent = agent0 if pi == 0 else agent1
                agent.observe_event(f"你当前手牌{len(hand)}张，需弃1张。手牌：{', '.join(str(c) for c in hand)}。")
                my_hp = state.players[pi].hp
                opp_hp = state.players[1 - pi].hp
                discard_card, thought = game_agents.choose_one_to_discard(
                    agent, hand, _memory_context(agent),
                    my_hp=my_hp, opponent_hp=opp_hp,
                )
                removed = state.remove_from_hand(pi, discard_card)
                if removed:
                    state.discard.append(removed)
                emit({
                    "kind": "player_thought",
                    "player_index": pi,
                    "player_id": state.players[pi].player_id,
                    "phase": "discard",
                    "thought": thought,
                    "message": f"{state.players[pi].player_id} 弃牌时的想法：{thought[:100]}",
                })
                emit(referee.report_discard(pi, removed or discard_card))

        # 双方选牌出战
        for pi in (0, 1):
            hand = state.players[pi].hand
            if not hand:
                play_choices[pi] = None
                continue
            agent = agent0 if pi == 0 else agent1
            opp_shown = shown_to_opponent[1 - pi]
            agent.observe_event(f"请从手牌选1张出战。对手本回合展示：{opp_shown}。你的手牌：{', '.join(str(c) for c in hand)}。")
            my_hp = state.players[pi].hp
            opp_hp = state.players[1 - pi].hp
            opp_played = opponent_played[pi]  # 对手本局已出过的牌
            play_card, thought = game_agents.choose_one_to_play(
                agent, hand, opp_shown, _memory_context(agent),
                my_hp=my_hp, opponent_hp=opp_hp, opponent_played_this_game=opp_played,
            )
            play_choices[pi] = find_card_in_hand(hand, play_card) or play_card
            emit({
                "kind": "player_thought",
                "player_index": pi,
                "player_id": state.players[pi].player_id,
                "phase": "play",
                "thought": thought,
                "message": f"{state.players[pi].player_id} 出牌时的想法：{thought[:100]}",
            })
            emit(referee.report_play(pi, play_choices[pi]))

        c0, c1 = play_choices[0], play_choices[1]
        if c0 and c1:
            state.remove_from_hand(0, c0)
            state.remove_from_hand(1, c1)
            state.discard.append(c0)
            state.discard.append(c1)
            res = battle(c0, c1)
            if res == "win_a":
                state.damage(1)
                loser = 1
            elif res == "win_b":
                state.damage(0)
                loser = 0
            else:
                loser = None
            emit(referee.report_battle(c0, c1, res, loser))
            agent0.observe_event(referee.report_battle(c0, c1, res, loser)["message"])
            agent1.observe_event(referee.report_battle(c0, c1, res, loser)["message"])
            # 记录本局双方已出过的牌（用于后续回合的策略提示）
            session["opponent_played"][0].append(str(c1))  # 玩家0的对手(玩家1)出了c1
            session["opponent_played"][1].append(str(c0))  # 玩家1的对手(玩家0)出了c0

        emit(referee.report_round_end())

        for pi in (0, 1):
            if state.players[pi].hp <= 0:
                state.winner_index = 1 - pi
                break

    winner_index = state.winner_index
    if winner_index is not None:
        emit(referee.report_game_over(winner_index))
        winner_id = state.players[winner_index].player_id
        agent_win = agent0 if winner_index == 0 else agent1
        agent_lose = agent1 if winner_index == 0 else agent0
        agent_win.observe_event("你获胜了。")
        agent_lose.observe_event("你落败了。")
        speech = game_agents.win_speech(agent_win)
        emit({
            "kind": "win_speech",
            "player_id": winner_id,
            "message": speech,
        })
        agent_lose.receive_from_agent(winner_id, speech)
        msg1 = game_agents.interact_with_opponent(agent0, p1_id, "本局游戏体验")
        msg2 = game_agents.interact_with_opponent(agent1, p0_id, "本局游戏体验")
        emit({
            "kind": "interact",
            "from_id": p0_id,
            "to_id": p1_id,
            "message": msg1,
        })
        emit({
            "kind": "interact",
            "from_id": p1_id,
            "to_id": p0_id,
            "message": msg2,
        })
        report0 = agent0.final_report()
        report1 = agent1.final_report()
        emit({
            "kind": "player_report",
            "player_id": p0_id,
            "report": report0,
        })
        emit({
            "kind": "player_report",
            "player_id": p1_id,
            "report": report1,
        })
        game_summary = f"揭幕战对局，{round_index} 回合，{winner_id} 获胜。"
        analyst_text = analyst.analyze(report0, report1, game_summary)
        emit({
            "kind": "analyst_summary",
            "message": analyst_text,
        })
        session["winner_index"] = winner_index
        session["player_reports"] = [report0, report1]
        session["analyst_summary"] = analyst_text

    session["ended_at"] = datetime.now(timezone.utc).isoformat()
    return session


def run_playtest_sync(
    run_id: Optional[str] = None,
    run_log_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """同步运行一局，并将完整 session（含 events）写入 run_log_dir 下 run_id.json。"""
    run_id = run_id or uuid.uuid4().hex
    session = run_playtest(run_id, event_callback=None)
    if run_log_dir:
        import os
        os.makedirs(run_log_dir, exist_ok=True)
        path = os.path.join(run_log_dir, f"{run_id}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "run_id": run_id,
                    "player_ids": session["player_ids"],
                    "player_names": session["player_names"],
                    "winner_index": session.get("winner_index"),
                    "events": session["events"],
                    "player_reports": session.get("player_reports", []),
                    "analyst_summary": session.get("analyst_summary", ""),
                    "ended_at": session.get("ended_at"),
                },
                f,
                ensure_ascii=False,
                indent=2,
            )
    return session
