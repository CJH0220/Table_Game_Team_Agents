# 揭幕战（Opening Battle）游戏测试模块说明

本模块实现了：

- **揭幕战规则引擎**（卡牌、牌库、手牌、结算）
- **程序式裁判**（把引擎状态转成易读事件）
- **对局编排器**（两名玩家 Agent + 裁判 + 分析师；写 events；支持 SSE 流式与回放）
- **LLM 决策封装**（严格格式解析、防幻觉、控上下文长度、超长重试）

## 目录与文件

- `backend/app/game/__init__.py`
  - 仅用于标记 package（目前仅包含注释）
- `backend/app/game/engine.py`
  - 纯规则引擎（无 LLM、无日志）
- `backend/app/game/referee.py`
  - 程序式裁判（生成可展示事件）
- `backend/app/game/orchestrator.py`
  - 对局编排（串联 agent、调用决策、emit 事件、收尾总结）
- `backend/app/game/game_agents.py`
  - LLM 决策提示词 + 解析器 + 上下文截断/重试

## 1) 引擎层：`engine.py`

### `class Card`

- **字段**
  - `role: "cavalry" | "archer" | "pikeman"`
  - `level: int`（1/2/3）
- **方法**
  - `__str__()`：输出中文如 `骑兵2`
  - `to_display()`：等价于 `str(self)`（供展示）

### `make_deck() -> List[Card]`

- **作用**：构建并洗牌 60 张牌：
  - 每兵种 20 张：1级10、2级5、3级5

### `battle(card_a, card_b) -> "win_a" | "win_b" | "draw"`

- **作用**：执行“克制 + 同类型比等级”判定。
- **规则**
  - 同兵种：等级高者胜
  - 异兵种：骑克弓、弓克枪、枪克骑
  - 完全相同：`draw`

### `class PlayerState`

- **字段**
  - `player_id: str`
  - `hp: int`
  - `hand: List[Card]`
  - `max_hand: int = 5`
- **方法**
  - `hand_display() -> List[str]`：把手牌转为字符串列表

### `class GameState`

- **字段**
  - `deck: List[Card]`
  - `discard: List[Card]`
  - `players: List[PlayerState]`（长度 2）
  - `round_index: int`
  - `phase: str`
  - `winner_index: Optional[int]`
- **方法**
  - `player(index)`：取 `PlayerState`
  - `opponent_index(index)`：0↔1
  - `draw_cards(count)`：抽牌；若牌库空，洗入弃牌堆
  - `add_to_hand(player_index, cards)`：加到手牌
  - `remove_from_hand(player_index, card)`：按 `role+level` 从手牌移除一张
  - `discard_card(card)`：进弃牌堆
  - `damage(player_index)`：掉血 1（下限 0）

### `parse_card(s: str) -> Optional[Card]`

- **作用**：从中文牌名（如 `弓兵3`）解析成 `Card`。

### `find_card_in_hand(hand, card) -> Optional[Card]`

- **作用**：在 `hand` 中按 `role+level` 找到“实际对象引用”（避免比较/序列化误差）。

## 2) 裁判层：`referee.py`

### `class Referee`

- **定位**：维护一个 `GameState`，并提供“将关键节点转成可展示事件”的方法。
- **关键字段**
  - `player_ids: List[str]`
  - `state: GameState`
  - `RULES_TEXT: str`：规则摘要（用于展示/调试）
- **方法（report 系列，返回 Dict 事件）**
  - `get_rules()`
  - `report_game_start()`
  - `start_round()`
  - `report_draw(player_index, drawn)`
  - `report_show(player_index, shown)`
  - `report_play(player_index, card)`
  - `report_battle(card0, card1, result, loser_index)`
    - 平局会明确写：**双方血量变化均为 0**
  - `report_discard(player_index, card)`
  - `report_round_end()`
  - `report_game_over(winner_index)`
- **方法（do 系列）**
  - `do_draw()`、`do_play_and_battle()`、`remove_from_hand_and_discard()` 等存在但当前编排器主要直接操作 `state` 并使用 report 生成事件

## 3) 决策封装：`game_agents.py`

目标是尽量做到：

- **LLM 只负责策略与选择**（输出严格格式）
- **代码负责执行与校验**（只从允许列表中取牌）
- **控上下文长度**（避免 400 Range of input length）
- **减少幻觉**（禁止编造不存在的牌）

### `RULES_FOR_AGENTS`

- **作用**：给 LLM 的“极简规则摘要”，避免塞入过长规则全文。

### `_truncate(text, max_chars)`

- **作用**：通用截断（保留末尾）以减少 token。

### `_safe_agent_run(agent, prompt) -> str`

- **作用**
  - LLM 调用前 sleep（降低频率）
  - 捕获 `Range of input length` 类错误时，用更短 prompt（截断到 1800 chars）重试一次

### 选择/解析相关

- `_cards_to_choices(cards) -> List[str]`：把牌转字符串列表
- `_parse_index_choice(response, allowed) -> Optional[Card]`
  - 从 `选择: N` 解析编号（1-based）并映射到 `allowed`
- `_parse_card_from_response(response, allowed) -> Optional[Card]`
  - 优先按 `选择: N`
  - 兼容旧写法：直接写 `骑兵2` 等，但必须出现在 `allowed` 中

### 对局中的三类决策

> 这些函数都返回 `(Card, thought_text)`，其中 `thought_text` 会被编排器作为 `player_thought` 事件流式展示。

- `choose_one_from_drawn(agent, drawn_cards, opponent_id, memory_context, my_hp, opponent_hp)`
  - 从“本回合抽到的两张”里选一张 **展示** 给对手（展示仅信息，不弃牌）
- `choose_one_to_play(agent, hand, opponent_shown, memory_context, my_hp, opponent_hp, opponent_played_this_game)`
  - 从 **手牌** 选择一张出战
  - prompt 内包含“博弈提示”：展示牌可能是诱饵，要考虑对手可能改打其它牌
- `choose_one_to_discard(agent, hand, memory_context, my_hp, opponent_hp)`
  - 当手牌超过 5 时弃 1 张

### 赛后与互动

- `win_speech(agent) -> str`：获胜感言
- `interact_with_opponent(agent, opponent_id, topic) -> str`：调用 `PlaytestAgent.generate_message()`

## 4) 对局编排：`orchestrator.py`

### `_memory_context(agent, max_lines=6, max_chars=600) -> str`

- **作用**：把 `PlaytestAgent.memory` 截断成短上下文，传给决策函数。
- **原因**：避免 prompt 过长导致模型输入长度错误。

### `_emit(session, event, event_callback)`

- **作用**：统一写入 `session["events"]`，并在有 `event_callback` 时推送给 SSE。

### `run_playtest(run_id, event_callback=None) -> session`

- **作用**：跑完整一局揭幕战测试并返回 session（playtest_api 会序列化后落盘/回放）。
- **关键流程（高层）**
  - `sample_personas(2)` 抽取两个 persona
  - 创建：
    - `PlaytestAgent` * 2
    - `Referee`
    - `ExperienceAnalystAgent`
  - `emit(game_start)`
  - 循环直到 `state.winner_index`：
    - `emit(round_start)`
    - 两名玩家依次：
      - 抽 2 张（都入手）→ `emit(draw)`
      - `choose_one_from_drawn()` → `emit(player_thought phase=show)` + `emit(show)`
    - 若手牌 > 5：`choose_one_to_discard()` → `emit(player_thought phase=discard)` + `emit(discard)`
    - 两名玩家各自 `choose_one_to_play()`：
      - `emit(player_thought phase=play)` + `emit(play)`
    - 结算 `battle()`：
      - 扣血（败方 -1；平局双方 0）
      - `emit(battle)`
      - 记录“对手本局已出过的牌” `session["opponent_played"]`，供后续回合推理使用
    - `emit(round_end)`
    - 检查血量是否触发胜负
  - 收尾：
    - `emit(game_over)`
    - `win_speech()`、双方互聊 `interact_with_opponent()`
    - 两名玩家 `final_report()`
    - 分析师 `analyst.analyze(report0, report1, game_summary)`
    - 写入 `session["winner_index"/"player_reports"/"analyst_summary"/"ended_at"]`

### `run_playtest_sync(run_id=None, run_log_dir=None) -> session`

- **作用**：同步跑一局并可把 session 以 `run_id.json` 写入指定目录（更多用于脚本/调试）。

## 5) 与 API / 前端的连接点

- API：`backend/app/api/playtest_api.py`
  - `_run_in_thread()` 调用 `run_playtest(..., event_callback=on_event)`
  - `on_event(ev)`：将 `ev` 放入队列，供 `/playtest/stream/{run_id}` SSE 推送
- 前端：`frontend/src/views/PlaytestView.vue`
  - `EventSource(playtestStreamUrl(run_id))` 订阅 SSE
  - 事件按 `kind` 渲染（`player_thought` 会展示 `thought`，`error` 会展示堆栈）

