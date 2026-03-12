from pydantic import BaseModel

class DesignResponse(BaseModel):

    original_text: str

    improved_text: str
