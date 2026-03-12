# 后端 API 说明（前端如何调用）

本文面向“前端/联调”，按 **请求 → 处理链路 → 响应** 的角度介绍后端接口。

## 基本信息

- **服务入口**：`backend/main.py`
- **默认地址（前端当前写死）**：`http://localhost:8000`

## 1) 策划工作台 API（`backend/app/api/design_api.py`）

### `POST /design`

- **用途**：对输入 `game_text` 做“主策建议 + 文案策划改写”后的最终文本输出。
- **请求体**：`DesignRequest`
  - `game_text: string`
- **处理链路**
  - `design_text()` → `DesignService.process(text)`
  - `ChiefDesignerAgent.analyze()` → `NarrativeAgent.improve()`
- **响应体**：`DesignResponse`
  - `original_text`
  - `improved_text`

### `POST /task`

- **用途**：统一入口，自动路由到 `copy_edit / mechanics / image / unsupported`。
- **请求体**：`TaskRequest`
  - `user_input: string`
- **处理链路**
  - `handle_task()` → `DesignService.process_user_input(user_input)`
  - `ChiefDesignerAgent.classify_with_trace()`：
    - 先关键词命中（减少 LLM 调用）
    - 未命中时用 LLM 输出严格 JSON（`{"task_type":"..."}`）
  - 再按类型执行：
    - `copy_edit`：`chief.analyze()` + `narrative.improve()`
    - `mechanics`：`MechanicsDesignerAgent.design()`
    - `image`：`ActDesignerAgent.to_image_prompt()` + `DoubaoImageService.generate_image_url()`
  - `RunLogService.write()`：写 `backend/logs/<run_id>.json`
- **响应体**：`TaskResponse`
  - `task_type`, `message`
  - 可选字段：`improved_text / mechanics_text / image_prompt / image_url / run_id`

### `GET /logs`

- **用途**：列出策划工作台历史日志（`backend/logs/*.json`）。
- **参数**
  - `limit`（默认 50）
- **处理链路**
  - `RunLogService.list_runs(limit)`
- **响应**
  - `{ "items": [ { run_id, file, size, mtime }, ... ] }`

### `GET /logs/{run_id}`

- **用途**：读取某次任务的完整日志 JSON。
- **处理链路**
  - `RunLogService.read(run_id)`

## 2) 游戏测试 API（`backend/app/api/playtest_api.py`）

所有路径前缀：`/playtest`

### `POST /playtest/start`

- **用途**：开始一局揭幕战自动测试，返回 `run_id`。
- **处理链路**
  - 创建 `Queue`
  - 保存到 `_playtest_sessions[run_id]`
  - 启动后台线程 `_run_in_thread(run_id, queue)`
    - 线程内执行：`app.game.orchestrator.run_playtest(run_id, event_callback)`
    - `event_callback(ev)` 会把事件 `put` 进队列（供 SSE 推送）
    - 结束后写入 `backend/logs/playtest_<run_id>.json`
    - 异常时推送事件：`{kind:"error", message, detail}`，最终仍推送 `stream_end`
- **响应**
  - `{ run_id: string, message: string }`

### `GET /playtest/stream/{run_id}`（SSE）

- **用途**：以 Server-Sent Events 方式持续推送对局事件；前端用 `EventSource` 订阅。
- **输出格式**
  - 每条消息：`data: <json>\n\n`
  - 结束标志：`{"kind":"stream_end"}`
- **事件来源**
  - 由后台线程把事件写入 queue
  - `playtest_stream()` 中 `event_generator()` 不断 `get_nowait()` 取出并 yield

### `GET /playtest/session/{run_id}`

- **用途**：获取对局完整结果（适合回放）。
- **行为**
  - 若内存中已有会话：直接返回序列化后的 session
  - 若内存没有：尝试读取 `backend/logs/playtest_<run_id>.json`
  - 若仍找不到：404
  - 若对局进行中：202
  - 若对局线程异常且未产出 session：500

### `GET /playtest/logs`

- **用途**：列出历史对局文件（`backend/logs/playtest_*.json`）。
- **参数**
  - `limit`（默认 30）
- **响应**
  - `{ items: [ { run_id, file, size, mtime }, ... ] }`

## 3) SSE 事件（PlaytestEvent）字段约定

前端类型在 `frontend/src/services/api.ts`：

- **必备字段**
  - `kind: string`
- **常见字段（按事件类型出现）**
  - `message?: string`
  - `round?: number`
  - `player_id?: string`
  - `player_index?: number`
  - `phase?: "show" | "discard" | "play" | string`
  - `thought?: string`（玩家思考内容）
  - `report?: string`（局后报告）
  - `detail?: string`（错误堆栈）

后端事件主要在 `app/game/referee.py`（裁判 report）和 `app/game/orchestrator.py`（编排器 emit）产生。

