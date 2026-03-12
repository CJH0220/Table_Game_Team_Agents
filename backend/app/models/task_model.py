from enum import Enum
from typing import Optional, Literal

from pydantic import BaseModel, Field


class TaskType(str, Enum):
    COPY_EDIT = "copy_edit"
    IMAGE = "image"
    MECHANICS = "mechanics"
    UNSUPPORTED = "unsupported"


class TaskRequest(BaseModel):
    user_input: str = Field(..., min_length=1)


class TaskResponse(BaseModel):
    task_type: Literal["copy_edit", "image", "mechanics", "unsupported"]
    message: str

    improved_text: Optional[str] = None
    image_prompt: Optional[str] = None
    image_url: Optional[str] = None
    mechanics_text: Optional[str] = None
    run_id: Optional[str] = None
