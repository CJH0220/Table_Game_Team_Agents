# Agents（LLM 角色）说明

本项目的 Agent 均基于 `hello_agents.SimpleAgent`，统一复用 `backend/app/config.py` 中的 `llm` 实例（从 `backend/app/.env` 加载配置）。

## 共同约定

- **Agent 不负责 HTTP / UI**：Agent 只负责“文本理解/生成/决策/总结”
- **编排在 Service/Orchestrator**：由 `DesignService` 或 `run_playtest()` 把多个 Agent 串成可执行流程

## 1) 策划工作台 Agents（`backend/app/agents/*_agent.py`）

### `backend/app/agents/chief_designer_agent.py`

#### `class ChiefDesignerAgent(SimpleAgent)`

- **定位**：主策（路由 + 给文案/机制的高层建议）。
- **方法**
  - **`analyze(text: str) -> str`**
    - 生成“主策分析与文案修改建议”，供 `NarrativeAgent.improve()` 使用
  - **`classify_with_trace(user_input: str) -> tuple[TaskType, dict]`**
    - 先做关键词命中（`image_kw/copy_kw/mech_kw`）降低 LLM 调用
    - 未命中时用 LLM 输出严格 JSON：`{"task_type":"copy_edit"|"image"|"mechanics"|"unsupported"}`
    - 返回任务类型 + trace（用于落盘日志）
  - **`classify(user_input: str) -> TaskType`**
    - `classify_with_trace()` 的简化包装

### `backend/app/agents/narrative_designer_agent.py`

#### `class NarrativeAgent(SimpleAgent)`

- **定位**：文案策划。只输出“最终文本”，不输出分析。
- **方法**
  - **`improve(text: str, guidance: str) -> str`**
    - 将 `ChiefDesignerAgent` 的建议与用户文本组合为 prompt，输出改写后的最终版本

### `backend/app/agents/mechanics_designer_agent.py`

#### `class MechanicsDesignerAgent(SimpleAgent)`

- **定位**：机制设计师。按固定结构输出机制方案（概述/循环/流程/关键机制/数值建议/风险对策）。
- **方法**
  - **`design(user_input: str) -> str`**

### `backend/app/agents/act_designer_agent.py`

#### `class ActDesignerAgent(SimpleAgent)`

- **定位**：美术策划，把用户需求改写为“文生图 prompt”。
- **方法**
  - **`to_image_prompt(user_input: str) -> str`**

## 2) 游戏测试 Agents（揭幕战）

### `backend/app/agents/player_personas.py`

#### `@dataclass PlayerPersona`

- **字段**
  - `id`：玩家标识（用作对局中的 `player_id`）
  - `name`：展示用名称
  - `segment`：分群标签
  - `description`：完整 persona 文本（会进入玩家 Agent 的系统 prompt）

#### `PERSONAS: List[PlayerPersona]`

- **作用**：persona 池（供随机抽取）

#### `all_personas() -> Sequence[PlayerPersona]`

- **作用**：返回全部 persona（拷贝 list）

#### `sample_personas(count: int, seed: int | None = None) -> List[PlayerPersona]`

- **作用**：不放回随机抽取 `count` 个 persona（可选 seed 用于复现）

### `backend/app/agents/playtest_agent.py`

#### `class PlaytestAgent(SimpleAgent)`

- **定位**：测试玩家。拥有 persona + 短时/长时记忆（列表），并能在局后输出评分与建议。
- **关键属性**
  - `player_id: str`
  - `persona: str`
  - `_memory: List[str]`：事件记忆缓冲
- **方法**
  - **`from_persona(persona: PlayerPersona) -> PlaytestAgent`**
    - 使用 `persona.id` 作为 `player_id`
    - 使用 `persona.description` 作为系统 prompt 的“身份设定”
  - **`memory -> List[str]`**
    - 返回记忆的拷贝
  - **`remember(event: str) -> None`**
    - 把一条文本写入记忆
  - **`observe_event(description: str) -> None`**
    - 编排器用它记录“系统事件”（回合开始/抽牌/结算等）
  - **`receive_from_agent(sender: str, message: str) -> None`**
    - 记录来自其它 Agent 的消息
  - **`generate_message(to_agent: str, topic: str) -> str`**
    - 基于最近记忆生成对话消息，并写回自身记忆
  - **`final_report() -> str`**
    - 基于整局记忆输出体验报告与评分（固定结构：整体感受/亮点/问题/建议/评分）

### `backend/app/agents/experience_analyst_agent.py`

#### `class ExperienceAnalystAgent(SimpleAgent)`

- **定位**：体验分析师。读取两名玩家报告，输出面向策划的综合总结。
- **方法**
  - **`analyze(player1_report: str, player2_report: str, game_summary: str="") -> str`**

## 3) Agent 在哪里被调用

- 策划工作台：`backend/app/services/design_service.py`
  - `ChiefDesignerAgent` 决定路由；其余 Agent 执行对应任务
- 揭幕战测试：`backend/app/game/orchestrator.py`
  - 创建 `PlaytestAgent`（2名）+ `ExperienceAnalystAgent`
  - 对局中每个阶段调用 `backend/app/game/game_agents.py` 中的决策封装函数

