# 前端（Vue 3 + Vite）模块说明

## 技术栈与入口

- **构建工具**：Vite（`frontend/vite.config.ts`）
- **框架**：Vue 3（`frontend/package.json`）
- **语言**：TypeScript（`frontend/tsconfig.json`，`strict: false`）
- **入口**：`frontend/src/main.ts`（创建并挂载 `App.vue`）

## 页面与组件结构

### `frontend/src/App.vue`

- **作用**：应用壳与顶栏导航（两个 tab：`策划工作台` / `游戏测试`）。
- **关键状态**
  - `tab = ref("editor")`：控制显示 `EditorView` 或 `PlaytestView`
- **渲染关系**
  - `EditorView`：`frontend/src/views/EditorView.vue`
  - `PlaytestView`：`frontend/src/views/PlaytestView.vue`

### `frontend/src/views/EditorView.vue`（策划工作台）

- **作用**：提交需求、展示结果、查看历史日志。
- **依赖 API（来自 `frontend/src/services/api.ts`）**
  - `submitTask(userInput)`：`POST /task`
  - `listLogs(limit)`：`GET /logs`
  - `getLog(runId)`：`GET /logs/{run_id}`
- **关键函数**
  - `submit()`：提交输入并展示 `TaskResponse`
  - `refreshLogs()`：刷新历史列表
  - `loadLog(runId)`：加载并展示某次日志 JSON
  - `saveImage()`：对图片结果进行下载（注意跨域限制的兜底提示）

### `frontend/src/views/PlaytestView.vue`（揭幕战游戏测试）

- **作用**
  - 开始一局游戏测试
  - 通过 **SSE** 流式展示每一步事件（按回合分隔）
  - 展示后端错误（含堆栈 detail）
  - 展示历史对局列表并支持回放（读取落盘 session）
  - 右侧提供「规则说明书（纯文本）」帮助理解
- **依赖 API（来自 `frontend/src/services/api.ts`）**
  - `playtestStart()`：`POST /playtest/start`
  - `playtestStreamUrl(runId)`：构造 SSE URL（`/playtest/stream/{runId}`）
  - `playtestListLogs(limit)`：`GET /playtest/logs`
  - `playtestSession(runId)`：`GET /playtest/session/{runId}`
- **关键状态**
  - `runId`：当前对局 ID
  - `running`：是否正在跑对局（按钮禁用逻辑）
  - `streaming`：是否正在接收 SSE
  - `events: PlaytestEvent[]`：事件流/回放数据
  - `historyItems: PlaytestLogItem[]`：历史对局列表
  - `streamError` / `streamErrorDetail`：后端错误提示
  - `replayMode` / `replayRunId`：回放态标识
- **关键函数**
  - `loadHistory()`：刷新历史对局
  - `replay(runId)`：加载回放（一次性取 session.events）
  - `startGame()`：
    - 调用 `playtestStart()` 获取 run_id
    - `new EventSource(playtestStreamUrl(run_id))`
    - `es.onmessage`：
      - `kind === "stream_end"`：停止接收、刷新历史
      - `kind === "error"`：写入 `streamError` 并仍把事件追加到列表
      - 否则追加到 `events`
    - `es.onerror`：显示“连接中断或服务器错误”并停止

## API 封装层

### `frontend/src/services/api.ts`

该文件统一封装后端 HTTP 调用与类型，分为两组：

#### 策划工作台

- `improveText(text)`：`POST /design`（历史遗留/备用）
- `submitTask(userInput)`：`POST /task`
- `listLogs(limit)`：`GET /logs`
- `getLog(runId)`：`GET /logs/{run_id}`
- `TaskResponse` / `LogListItem` 类型

#### 游戏测试（揭幕战）

- `playtestStart()`
- `playtestStreamUrl(runId)`
- `playtestSession(runId)`
- `playtestListLogs(limit)`
- `PlaytestLogItem` / `PlaytestSession` / `PlaytestEvent` 类型

> 注意：当前 base URL 采用硬编码 `http://localhost:8000`。如果要支持多环境，建议改为从 Vite env 读取（例如 `import.meta.env.VITE_API_BASE`）。

## 与后端事件的渲染约定

`PlaytestView.vue` 根据 `PlaytestEvent.kind` 做条件渲染，常见 kind：

- `game_start` / `round_start` / `round_end` / `game_over`
- `draw` / `show` / `discard` / `play` / `battle`
- `player_thought`（展示 LLM 思考文本）
- `player_report`（玩家局后报告）
- `analyst_summary`（体验分析师总结）
- `error`（后端异常事件，含 `detail` 堆栈）

这些事件由后端 `backend/app/game/orchestrator.py` 与 `backend/app/game/referee.py` 产生，并由 `backend/app/api/playtest_api.py` 以 SSE 推送。

