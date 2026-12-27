from pydantic import BaseModel


class Reply(BaseModel):
    intent: str
    answer: str
