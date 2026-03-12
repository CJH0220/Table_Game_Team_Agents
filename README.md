# Table_game_team_easy

一个「桌游策划工作台 + 自动对局游戏测试」项目：

- **策划工作台（Editor）**：主策 Agent 自动路由到文案/机制/美术（文生图）并保存运行日志
- **游戏测试（Playtest / 揭幕战）**：两名玩家 Agent 自动对战 + 程序裁判 + 体验分析师；**SSE 流式**展示每回合事件，并支持历史对局回放

更详细的逐文件/逐函数说明见 `docs/`（入口：`docs/README.md`）。

## 项目示意图（核心模块与数据流）

```text
                          用户
                           │
                 ┌─────────┴─────────┐
                 │                   │
            前端 UI              前端 UI
         (EditorView)        (PlaytestView)
                 │                   │
                 └─────────┬─────────┘
                           │
                    FastAPI 后端 API
                 (/task, /logs, /playtest/*)
                           │
           ┌───────────────┴────────────────┐
           │                                │
   策划工作台流程                      揭幕战测试流程
   (/task, /logs)                     (/playtest/*)
           │                                │
   主策划 Agent (ChiefDesigner)      揭幕战对局编排器
           │                          run_playtest(...)
   ┌───────┼────────┬────────┐            │
   │       │        │        │            │
文案策划  机制设计  美术策划  日志服务   两名测试玩家 Agents
 Agent     Agent     Agent   RunLog     (PlaytestAgents)
(Narrative)(Mechanics)(Act)  Service        │
   │                   │                    │
   │                   └─ 调用豆包文生图    │
   │                       (DoubaoImage)    │
   │                                        │
   └─ 返回文本/图片结果给前端 ◀───────────┐  │
                                         │  │
                           程序裁判 Referee + 游戏引擎 Engine
                                         │
                          玩家体验分析 Agent (ExperienceAnalyst)
                                         │
                                     游戏测试日志
                          (backend/logs/*.json, playtest_*.json)
                                         │
                                    前端历史回放视图
                              (Editor 日志查看 / Playtest 回放)
```

## 目录结构

- `backend/`：FastAPI 后端
  - `backend/main.py`：FastAPI app 入口
  - `backend/app/config.py`：加载 `backend/app/.env` 并创建 `llm`
  - `backend/app/api/design_api.py`：策划工作台 API（`/task`、`/logs` 等）
  - `backend/app/api/playtest_api.py`：揭幕战测试 API（`/playtest/*`，含 SSE）
  - `backend/app/agents/`：各类 Agent（主策/文案/机制/美术/玩家/分析师）
  - `backend/app/game/`：揭幕战引擎、裁判、编排器、LLM 决策封装
  - `backend/requirements.txt`：Python 依赖
  - `backend/logs/`：运行日志落盘目录（自动创建）
- `frontend/`：Vue 3 + Vite 前端
  - `frontend/src/App.vue`：顶部 tab（策划工作台/游戏测试）
  - `frontend/src/views/EditorView.vue`：策划工作台 UI
  - `frontend/src/views/PlaytestView.vue`：对局流式 UI + 历史回放 + 规则说明书
  - `frontend/src/services/api.ts`：后端 API 封装（Axios + 类型）

## 环境准备

### 后端（Python）

建议使用虚拟环境（Conda/venv 均可）。依赖在 `backend/requirements.txt`。

### 前端（Node.js）

需要 Node.js（建议 18+ 或 20+）与 npm。

## 如何运行（从导包到打开前端界面）

下面以 **Windows PowerShell** 为例。

### 1) 配置后端 `.env`

后端会从 `backend/app/.env` 读取 LLM/文生图配置（由 `backend/app/config.py` 加载）。

- 路径：`backend/app/.env`
- 说明：你已经在项目里维护该文件；如果要换模型/Key，改这里即可

### 2) 启动后端（FastAPI）

在项目根目录执行：

```powershell
cd "e:\llm\hello_agents\Table_game_team_easy\backend"
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

启动后可验证：

- `GET http://localhost:8000/` 应返回 `{"message":"Boardgame AI Agent Running"}`

### 3) 启动前端（Vite）

新开一个 PowerShell：

```powershell
cd "e:\llm\hello_agents\Table_game_team_easy\frontend"
npm install
npm run dev
```

Vite 启动后，终端会输出一个本地地址（通常是 `http://localhost:5173`）。用浏览器打开它即可进入前端界面。

## 运行流程（从 import 到页面交互）

### A. 后端启动时发生了什么

1. **`uvicorn main:app` 导入 `backend/main.py`**
2. `backend/main.py` 导入并创建 FastAPI：
   - `from app.api.design_api import router`
   - `from app.api.playtest_api import router as playtest_router`
   - `app = FastAPI(...)`
   - `app.include_router(router)` 挂载 Editor API
   - `app.include_router(playtest_router)` 挂载 Playtest API
3. 各个 `app/agents/*.py` 在被使用时，会 import `app.config.llm`
4. `backend/app/config.py` 执行：
   - `load_dotenv(backend/app/.env)`
   - `llm = HelloAgentsLLM()`（hello_agents 会读取 env 并选择 provider）

### B. 打开前端页面后发生了什么

1. 浏览器打开 Vite 地址 → 入口 `frontend/src/main.ts`
2. `createApp(App).mount("#app")` 挂载 `frontend/src/App.vue`
3. `App.vue` 默认显示 `EditorView.vue`，可以切换到 `PlaytestView.vue`
4. 前端通过 `frontend/src/services/api.ts` 调用后端：
   - Editor：Axios `POST /task`、`GET /logs`、`GET /logs/{run_id}`
   - Playtest：`POST /playtest/start`、SSE `GET /playtest/stream/{run_id}`、`GET /playtest/logs`、`GET /playtest/session/{run_id}`

## 两条功能主线的端到端流程

### 1) 策划工作台（Editor）

1. 前端 `EditorView.vue` 点击提交
2. 调用 `submitTask()` → `POST /task`
3. 后端 `design_api.handle_task()` → `DesignService.process_user_input()`
4. 主策 `ChiefDesignerAgent.classify_with_trace()` 决定任务类型：
   - `copy_edit`：主策分析 → 文案改写
   - `mechanics`：机制方案输出
   - `image`：生成文生图 prompt → 调用 `DoubaoImageService` 拿图片 URL
5. 后端将过程与结果写入 `backend/logs/<run_id>.json`
6. 前端展示结果，并可从日志列表回看历史

### 2) 揭幕战游戏测试（Playtest）

1. 前端 `PlaytestView.vue` 点击“开始一局游戏测试”
2. 调用 `playtestStart()` → `POST /playtest/start` 获取 `run_id`
3. 前端立刻创建 `EventSource("/playtest/stream/{run_id}")` 订阅 SSE
4. 后端 `playtest_api` 启动后台线程运行 `run_playtest()`：
   - 两名 `PlaytestAgent`（随机 persona）
   - `Referee`（程序裁判）
   - `ExperienceAnalystAgent`（局后总结）
   - 每一步 emit 事件（draw/show/play/battle/player_thought 等）进入 SSE
5. 对局结束：
   - SSE 推送 `{"kind":"stream_end"}`
   - 后端落盘 `backend/logs/playtest_<run_id>.json`
6. 前端右侧“历史对局”可点击回放：
   - `GET /playtest/session/{run_id}` 取完整 `events` 一次性渲染

## 常见问题

### 1) 前端请求不到后端

- 确认后端在 `http://localhost:8000` 运行
- 当前前端 `api.ts` 写死了 `http://localhost:8000`，如果你改了端口，需要同步修改

### 2) LLM 报输入过长（Range of input length）

- Playtest 决策层已做：
  - 记忆截断（`orchestrator._memory_context`）
  - 超长重试（`game_agents._safe_agent_run`）
- 仍出现时，通常是 `.env` 对应模型上下文窗口较小或输出过长，需要进一步缩短提示词或换更大上下文模型

---

更多实现细节与逐文件说明见 `docs/README.md`。

