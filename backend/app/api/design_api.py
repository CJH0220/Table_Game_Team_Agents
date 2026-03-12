from fastapi import APIRouter
from app.models.request_model import DesignRequest
from app.models.response_model import DesignResponse
from app.models.task_model import TaskRequest, TaskResponse
from app.services.design_service import DesignService
from app.services.run_log_service import RunLogService

router = APIRouter()

service = DesignService()
runlog = RunLogService()


@router.post("/design", response_model=DesignResponse)
def design_text(request: DesignRequest):

    improved = service.process(request.game_text)

    return DesignResponse(
        original_text=request.game_text,
        improved_text=improved
    )


@router.post("/task", response_model=TaskResponse)
def handle_task(request: TaskRequest):
    return service.process_user_input(request.user_input)


@router.get("/logs")
def list_logs(limit: int = 50):
    return {"items": runlog.list_runs(limit=limit)}


@router.get("/logs/{run_id}")
def get_log(run_id: str):
    return runlog.read(run_id)
