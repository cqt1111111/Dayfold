from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ClosureAnalyzeRequest(BaseModel):
    brain_dump: str = Field(min_length=1, max_length=500)
    current_time: str
    target_sleep_time: str


class ClosureItem(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    reason: str = Field(min_length=1, max_length=120)


class CloseNowItem(ClosureItem):
    estimated_minutes: int = Field(ge=1, le=5)


class ClosurePlan(BaseModel):
    summary: str = Field(max_length=120)
    close_now: Optional[CloseNowItem] = None
    needs_attention: Optional[ClosureItem] = None
    tomorrow: list[ClosureItem] = Field(default_factory=list, max_length=4)
    let_go: list[ClosureItem] = Field(default_factory=list, max_length=3)
    closure_message: str = Field(max_length=120)


class ClosureAnalyzeResponse(ClosurePlan):
    session_id: UUID


class ClosureCompleteRequest(BaseModel):
    completed: bool


class ClosureCompleteResponse(BaseModel):
    success: bool
    message: str
