# 架构总览（前端/后端/游戏测试）

## 项目目标与两条主线

本项目当前主要包含两条功能主线：

- **策划工作台（Editor）**：用户输入需求 → 后端多 Agent 路由/处理 → 前端展示文本/图片结果与历史日志
- **游戏测试（Playtest / 揭幕战）**：后端跑一局自动对战（两名玩家 Agent + 裁判 + 分析师）→ **SSE 流式**推送每一步事件 → 前端按回合展示，并支持历史对局回放

## 目录结构速览

- `backend/`：FastAPI 服务端
  - `backend/main.py`：FastAPI 应用入口，挂载路由
  - `backend/app/api/`：HTTP API
  - `backend/app/agents/`：基于 `hello_agents` 的 Agent 封装
  - `backend/app/services/`：业务服务（日志、文生图等）
  - `backend/app/game/`：揭幕战引擎、裁判、编排器、对 LLM 决策封装
  - `backend/app/.env`：LLM / 图片接口等配置（由 `backend/app/config.py` 加载）
  - `backend/logs/`：运行日志落盘（由 `RunLogService` 写入；playtest 也会写入 `playtest_<run_id>.json`）
- `frontend/`：Vue 3 + Vite 前端
  - `frontend/src/App.vue`：应用壳（顶部 tab 切换 Editor/Playtest）
  - `frontend/src/views/EditorView.vue`：策划工作台页
  - `frontend/src/views/PlaytestView.vue`：游戏测试页（SSE 流式 + 历史回放 + 规则说明）
  - `frontend/src/services/api.ts`：统一封装后端 API 调用

## 后端启动与路由挂载

后端入口在 `backend/main.py`：

- **`app = FastAPI(...)`**：创建应用
- **CORS**：允许前端跨域访问
- **`app.include_router(router)`**：挂载策划工作台相关 API（`backend/app/api/design_api.py`）
- **`app.include_router(playtest_router)`**：挂载游戏测试 API（`backend/app/api/playtest_api.py`）

## 前端与后端的调用关系（核心链路）

### 1) 策划工作台（Editor）链路

- 前端 `EditorView.vue`
  - 调用 `submitTask()` → `POST /task`
  - 调用 `listLogs()` → `GET /logs`
  - 调用 `getLog(runId)` → `GET /logs/{run_id}`
- 后端 `design_api.py`
  - `/task` → `DesignService.process_user_input()`
  - `/logs` & `/logs/{run_id}` → `RunLogService.list_runs()` / `RunLogService.read()`
- 后端 `DesignService.process_user_input()`
  - `ChiefDesignerAgent.classify_with_trace()`：先关键词命中，未命中再用 LLM 输出 JSON 分类
  - 根据分类调用：
    - 文案：`ChiefDesignerAgent.analyze()` + `NarrativeAgent.improve()`
    - 机制：`MechanicsDesignerAgent.design()`
    - 图片：`ActDesignerAgent.to_image_prompt()` + `DoubaoImageService.generate_image_url()`
  - 结果与过程写入 `RunLogService.write()`（落盘 JSON）

### 2) 游戏测试（揭幕战）链路

- 前端 `PlaytestView.vue`
  - `playtestStart()` → `POST /playtest/start`（拿到 `run_id`）
  - `EventSource(playtestStreamUrl(run_id))` → `GET /playtest/stream/{run_id}`（SSE 持续推送事件）
  - 历史回放：`playtestListLogs()` → `GET /playtest/logs`，点击后 `playtestSession(run_id)` → `GET /playtest/session/{run_id}`
- 后端 `playtest_api.py`
  - `/playtest/start`：启动后台线程 `_run_in_thread()` 跑一局
  - `/playtest/stream/{run_id}`：从队列读事件并按 SSE 格式 `data: <json>\n\n` 推送，直到 `stream_end`
  - `/playtest/session/{run_id}`：对局结束后可取完整会话（或直接从 `logs/playtest_<run_id>.json` 读取）
  - `/playtest/logs`：列出历史 `playtest_*.json`
- 后端 `orchestrator.py`
  - `run_playtest(run_id, event_callback)`：对局主循环
  - 每一步调用 `_emit()`：写入 `session["events"]`，并回调给 API 层进入 SSE 队列
- 后端 `game_agents.py`
  - 封装 LLM 决策提示词、严格解析 `选择: N`，并做 **上下文截断**与**超长重试**

## 日志与回放数据形态

### 设计工作台日志（`backend/logs/<run_id>.json`）

由 `RunLogService.write()` 写入，包含：

- `input`：原始输入
- `routing`：路由类型与 trace
- `agents`：各 Agent 输出
- `doubao`：图片输出或错误
- `timing_ms`：耗时

### 游戏测试日志（`backend/logs/playtest_<run_id>.json`）

由 `playtest_api._run_in_thread()` 写入（序列化去除不可 JSON 的对象），包含：

- `player_ids` / `player_names`
- `winner_index`
- `events`：**可回放**的事件序列
- `player_reports`：两名玩家局后报告
- `analyst_summary`：体验分析师总结
- `ended_at`

