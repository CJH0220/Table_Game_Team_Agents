"""
游戏测试 API：开始对局、SSE 流式推送每回合事件、查询会话结果。
"""
import asyncio
import json
import os
import threading
import traceback
import uuid
from datetime import datetime
from queue import Empty, Queue
from typing import Any, Dict

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.game.orchestrator import run_playtest

router = APIRouter(prefix="/playtest", tags=["playtest"])

# 进行中的会话：run_id -> { "queue": Queue, "session": dict | None, "status": str }
_playtest_sessions: Dict[str, Dict[str, Any]] = {}
_sessions_lock = threading.Lock()

PLAYTEST_LOG_DIR = "logs"
STREAM_END = {"kind": "stream_end"}


def _run_in_thread(run_id: str, event_queue: "Queue[Dict[str, Any]]") -> None:
    try:
        def on_event(ev: Dict[str, Any]) -> None:
            event_queue.put(ev)

        session = run_playtest(run_id, event_callback=on_event)
        with _sessions_lock:
            if run_id in _playtest_sessions:
                _playtest_sessions[run_id]["session"] = _serialize_session(session)
                _playtest_sessions[run_id]["status"] = "done"
        os.makedirs(PLAYTEST_LOG_DIR, exist_ok=True)
        path = os.path.join(PLAYTEST_LOG_DIR, f"playtest_{run_id}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(_serialize_session(session), f, ensure_ascii=False, indent=2)
    except Exception as e:
        err_msg = str(e)
        err_tb = traceback.format_exc()
        with _sessions_lock:
            if run_id in _playtest_sessions:
                _playtest_sessions[run_id]["status"] = "error"
                _playtest_sessions[run_id]["error"] = err_msg
        event_queue.put({
            "kind": "error",
            "message": err_msg,
            "detail": err_tb,
        })
    finally:
        event_queue.put(STREAM_END)


def _serialize_session(session: Dict[str, Any]) -> Dict[str, Any]:
    """移除不可序列化对象（referee, agents）。"""
    return {
        "run_id": session.get("run_id"),
        "player_ids": session.get("player_ids"),
        "player_names": session.get("player_names"),
        "winner_index": session.get("winner_index"),
        "events": session.get("events", []),
        "player_reports": session.get("player_reports", []),
        "analyst_summary": session.get("analyst_summary", ""),
        "ended_at": session.get("ended_at"),
    }


@router.post("/start")
def playtest_start() -> Dict[str, Any]:
    """开始一局游戏测试，返回 run_id；前端可据此订阅 SSE 流。"""
    run_id = uuid.uuid4().hex
    event_queue: "Queue[Dict[str, Any]]" = Queue()
    with _sessions_lock:
        _playtest_sessions[run_id] = {
            "queue": event_queue,
            "session": None,
            "status": "running",
        }
    t = threading.Thread(target=_run_in_thread, args=(run_id, event_queue))
    t.daemon = True
    t.start()
    return {"run_id": run_id, "message": "游戏测试已开始，请使用 /playtest/stream/{run_id} 订阅事件流。"}


@router.get("/stream/{run_id}")
async def playtest_stream(run_id: str):
    """SSE 流式返回本局每步事件，直至 stream_end。"""
    with _sessions_lock:
        if run_id not in _playtest_sessions:
            raise HTTPException(status_code=404, detail="会话不存在或已过期")
        entry = _playtest_sessions[run_id]
        queue: Queue = entry["queue"]

    async def event_generator():
        while True:
            try:
                ev = queue.get_nowait()
            except Empty:
                await asyncio.sleep(0.5)
                continue
            if ev.get("kind") == "stream_end":
                break
            payload = json.dumps(ev, ensure_ascii=False)
            yield f"data: {payload}\n\n"
        yield f"data: {json.dumps({'kind': 'stream_end'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/session/{run_id}")
def playtest_session(run_id: str) -> Dict[str, Any]:
    """获取已结束的会话完整数据（含 events、玩家报告、分析师总结）。"""
    with _sessions_lock:
        if run_id not in _playtest_sessions:
            # 尝试从日志文件读取
            path = os.path.join(PLAYTEST_LOG_DIR, f"playtest_{run_id}.json")
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            raise HTTPException(status_code=404, detail="会话不存在或未完成")
        entry = _playtest_sessions[run_id]
        if entry["session"] is not None:
            return entry["session"]
        if entry["status"] == "error":
            raise HTTPException(status_code=500, detail=entry.get("error", "运行出错"))
        raise HTTPException(status_code=202, detail="对局进行中，请订阅 /playtest/stream/{run_id} 或稍后再查。")


@router.get("/logs")
def playtest_list_logs(limit: int = 30) -> Dict[str, Any]:
    """列出游戏测试历史（仅 playtest_*.json）。"""
    if not os.path.isdir(PLAYTEST_LOG_DIR):
        return {"items": []}
    files = []
    for name in os.listdir(PLAYTEST_LOG_DIR):
        if name.startswith("playtest_") and name.endswith(".json"):
            run_id = name.replace("playtest_", "").replace(".json", "")
            full = os.path.join(PLAYTEST_LOG_DIR, name)
            try:
                st = os.stat(full)
                files.append((st.st_mtime, run_id, name, st.st_size))
            except OSError:
                continue
    files.sort(key=lambda x: x[0], reverse=True)
    items = [
        {"run_id": rid, "file": fname, "size": size, "mtime": datetime.fromtimestamp(mt).isoformat()}
        for mt, rid, fname, size in files[: max(1, limit)]
    ]
    return {"items": items}
