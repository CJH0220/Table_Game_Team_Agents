from pydantic import BaseModel

class DesignRequest(BaseModel):

    game_text: str