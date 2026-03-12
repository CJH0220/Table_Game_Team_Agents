# 后端（FastAPI）模块说明

## 入口与应用组装

### `backend/main.py`

- **作用**：FastAPI 应用入口；挂载路由；配置 CORS。
- **关键对象/函数**
  - **`app: FastAPI`**：应用实例
  - **`root()`**：`GET /` 健康检查式返回

## 配置加载与 LLM 实例

### `backend/app/config.py`

- **作用**：加载 `backend/app/.env` 并创建 `hello_agents` 的 LLM 实例，供所有 Agent 复用。
- **关键对象**
  - **`llm = HelloAgentsLLM()`**：统一的 LLM 客户端实例
- **关键逻辑**
  - `load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))`：确保读取的是 `backend/app/.env`

## API 层

### `backend/app/api/design_api.py`

- **作用**：策划工作台 API（文案优化/机制/文生图路由处理）+ 通用日志查询。
- **路由**
  - **`POST /design`** → `design_text()`
  - **`POST /task`** → `handle_task()`
  - **`GET /logs`** → `list_logs()`
  - **`GET /logs/{run_id}`** → `get_log()`
- **依赖**
  - `DesignService`（业务处理）
  - `RunLogService`（日志读写）

### `backend/app/api/playtest_api.py`

- **作用**：揭幕战游戏测试 API：开始对局、SSE 推送事件、获取回放会话、列历史。
- **路由（前缀 `/playtest`）**
  - **`POST /playtest/start`** → `playtest_start()`
  - **`GET /playtest/stream/{run_id}`** → `playtest_stream()`（SSE）
  - **`GET /playtest/session/{run_id}`** → `playtest_session()`
  - **`GET /playtest/logs`** → `playtest_list_logs()`
- **关键函数**
  - **`_run_in_thread(run_id, event_queue)`**：后台线程执行 `run_playtest()`；把事件写入队列；异常时推送 `kind="error"`；最后推送 `stream_end`
  - **`_serialize_session(session)`**：移除不可序列化对象（Agent/Referee），写入日志/返回前端
- **数据结构**
  - `_playtest_sessions: Dict[run_id, {"queue": Queue, "session": dict|None, "status": ...}]`：内存中保存进行中的会话

## Models（Pydantic）

### `backend/app/models/request_model.py`

- **`DesignRequest`**
  - 字段：`game_text: str`
  - 用于 `POST /design`

### `backend/app/models/response_model.py`

- **`DesignResponse`**
  - 字段：`original_text: str`, `improved_text: str`
  - 用于 `POST /design`

### `backend/app/models/task_model.py`

- **`TaskType(Enum)`**：`copy_edit | image | mechanics | unsupported`
- **`TaskRequest`**：`user_input: str`
- **`TaskResponse`**
  - `task_type`, `message`
  - 可选：`improved_text`, `image_prompt`, `image_url`, `mechanics_text`, `run_id`

## Services（业务服务）

### `backend/app/services/design_service.py`

- **`DesignService`**：策划工作台的“编排层”，把一次用户输入路由到不同 Agent/服务。
- **方法**
  - **`process(text: str) -> str`**
    - 直接做文案优化：`chief.analyze()` → `narrative.improve()`
  - **`process_user_input(user_input: str) -> TaskResponse`**
    - `chief.classify_with_trace()` 决定任务类型
    - `copy_edit`：`chief.analyze()` + `narrative.improve()`
    - `mechanics`：`mechanics.design()`
    - `image`：`act.to_image_prompt()` → `DoubaoImageService.generate_image_url()`
    - 将过程写入 `RunLogService.write(run_id, payload)`

### `backend/app/services/run_log_service.py`

- **`RunLogService`**：将每次运行落盘为 JSON，支持列表与读取。
- **方法**
  - `new_run_id() -> str`
  - `write(run_id, payload) -> path`
  - `list_runs(limit=50) -> List[Dict]`
  - `read(run_id) -> Dict`
- **`RunTimer`**
  - `ms() -> int`：返回从创建到当前的毫秒数

### `backend/app/services/doubao_image_service.py`

- **`DoubaoImageService`**：用 OpenAI 兼容接口调用豆包/火山引擎文生图。
- **方法**
  - `__init__(api_key?, base_url?, model?)`：从环境变量读取 `DOUBAO_*`
  - `generate_image_url(prompt, size="1024x1024") -> str`

## Agents（与 LLM 交互的封装）

Agent 详细说明见 `docs/backend/03-agents.md`。

## 其它文件

### `backend/app/fuck.py`

- **作用**：一个最小示例脚本（加载 `.env`、创建 `HelloAgentsLLM`、跑 `SimpleAgent` 对话）。
- **建议**：如果用于生产/提交代码库，通常可迁移到 `examples/` 或删除；目前不参与 FastAPI 运行流程。

