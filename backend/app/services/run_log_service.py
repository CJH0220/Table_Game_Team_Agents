import json
import os
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


class RunLogService:
    """
    每次请求落盘一份 JSON 日志，方便追溯各 Agent 输出与调用结果。
    默认目录：backend/logs/
    """

    def __init__(self, log_dir: Optional[str] = None):
        # log_dir 默认为 backend/logs（以 backend 为 cwd 运行 uvicorn 时）
        self.log_dir = log_dir or os.getenv("RUN_LOG_DIR", "logs")
        os.makedirs(self.log_dir, exist_ok=True)

    def new_run_id(self) -> str:
        return uuid.uuid4().hex

    def _path_for(self, run_id: str) -> str:
        return os.path.join(self.log_dir, f"{run_id}.json")

    def write(self, run_id: str, payload: Dict[str, Any]) -> str:
        payload = dict(payload)
        payload.setdefault("run_id", run_id)
        payload.setdefault("created_at", datetime.now(timezone.utc).isoformat())

        path = self._path_for(run_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return path

    def list_runs(self, limit: int = 50) -> List[Dict[str, Any]]:
        files = []
        for name in os.listdir(self.log_dir):
            if name.endswith(".json"):
                full = os.path.join(self.log_dir, name)
                try:
                    st = os.stat(full)
                    files.append((st.st_mtime, name, st.st_size))
                except OSError:
                    continue
        files.sort(key=lambda x: x[0], reverse=True)
        out: List[Dict[str, Any]] = []
        for mtime, name, size in files[: max(1, limit)]:
            run_id = name[:-5]
            out.append(
                {
                    "run_id": run_id,
                    "file": name,
                    "size": size,
                    "mtime": datetime.fromtimestamp(mtime).isoformat(),
                }
            )
        return out

    def read(self, run_id: str) -> Dict[str, Any]:
        path = self._path_for(run_id)
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)


class RunTimer:
    def __init__(self):
        self._t0 = time.time()

    def ms(self) -> int:
        return int((time.time() - self._t0) * 1000)
