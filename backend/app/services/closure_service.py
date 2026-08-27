import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models.closure_session import ClosureSession
from app.schemas.closure import (
    CloseNowItem,
    ClosureAnalyzeRequest,
    ClosureAnalyzeResponse,
    ClosureItem,
    ClosureCompleteResponse,
    ClosurePlan,
)
from app.services.llm_service import FALLBACK_PLAN, LLMService


class ClosureService:
    def __init__(self, llm_service: LLMService | None = None) -> None:
        self.llm_service = llm_service or LLMService()

    async def analyze(self, request: ClosureAnalyzeRequest, db: Session) -> ClosureAnalyzeResponse:
        plan = await self.llm_service.build_closure_plan(
            request.brain_dump,
            request.current_time,
            request.target_sleep_time,
        )
        plan = self._sanitize_plan(plan)

        session_id = uuid4()
        row = ClosureSession(
            id=str(session_id),
            brain_dump=request.brain_dump,
            current_time=request.current_time,
            target_sleep_time=request.target_sleep_time,
            plan_json=plan.model_dump_json(),
            status="planned",
        )
        db.add(row)
        db.commit()

        return ClosureAnalyzeResponse(session_id=session_id, **plan.model_dump())

    def complete(self, session_id: UUID, completed: bool, db: Session) -> ClosureCompleteResponse:
        row = self._get_row(session_id, db)
        if completed:
            row.status = "completed"
            row.completed_at = datetime.now(UTC)
            db.add(row)
            db.commit()
        return ClosureCompleteResponse(success=True, message="今天可以收工了。")

    def get_session(self, session_id: UUID, db: Session) -> dict:
        row = self._get_row(session_id, db)
        plan = json.loads(row.plan_json)
        return {
            "session_id": row.id,
            "brain_dump": row.brain_dump,
            "current_time": row.current_time,
            "target_sleep_time": row.target_sleep_time,
            "status": row.status,
            "created_at": row.created_at.isoformat(),
            "completed_at": row.completed_at.isoformat() if row.completed_at else None,
            "plan": plan,
        }

    def _get_row(self, session_id: UUID, db: Session) -> ClosureSession:
        row = db.get(ClosureSession, str(session_id))
        if row is None:
            raise HTTPException(status_code=404, detail="Session not found")
        return row

    def _sanitize_plan(self, plan: ClosurePlan) -> ClosurePlan:
        try:
            close_now = None
            if plan.close_now:
                close_now = CloseNowItem(
                    title=plan.close_now.title.strip()[:80],
                    reason=plan.close_now.reason.strip()[:120],
                    estimated_minutes=min(max(plan.close_now.estimated_minutes, 1), 5),
                )
            needs_attention = None
            if plan.needs_attention:
                needs_attention = ClosureItem(
                    title=plan.needs_attention.title.strip()[:80],
                    reason=plan.needs_attention.reason.strip()[:120],
                )
            used_titles: set[str] = set()
            close_now = self._dedupe_single(close_now, used_titles)
            needs_attention = self._dedupe_single(needs_attention, used_titles)
            tomorrow = self._dedupe_list(
                [
                    ClosureItem(title=item.title.strip()[:80], reason=item.reason.strip()[:120])
                    for item in plan.tomorrow[:4]
                    if item.title.strip() and item.reason.strip()
                ],
                used_titles,
            )
            let_go = self._dedupe_list(
                [
                    ClosureItem(title=item.title.strip()[:80], reason=item.reason.strip()[:120])
                    for item in plan.let_go[:3]
                    if item.title.strip() and item.reason.strip()
                ],
                used_titles,
            )
            closure_message = (plan.closure_message or FALLBACK_PLAN.closure_message).strip()[:120]
            if needs_attention and "不用继续处理" in closure_message:
                closure_message = "其他事情可以先放下。"
            return ClosurePlan(
                summary=(plan.summary or FALLBACK_PLAN.summary).strip()[:120],
                close_now=close_now,
                needs_attention=needs_attention,
                tomorrow=tomorrow,
                let_go=let_go,
                closure_message=closure_message,
            )
        except (ValidationError, ValueError):
            return FALLBACK_PLAN

    def _dedupe_single(
        self,
        item: ClosureItem | None,
        used_titles: set[str],
    ) -> ClosureItem | None:
        if item is None:
            return None
        key = self._title_key(item.title)
        if key in used_titles:
            return None
        used_titles.add(key)
        return item

    def _dedupe_list(self, items: list[ClosureItem], used_titles: set[str]) -> list[ClosureItem]:
        kept: list[ClosureItem] = []
        for item in items:
            key = self._title_key(item.title)
            if key in used_titles:
                continue
            used_titles.add(key)
            kept.append(item)
        return kept

    def _title_key(self, title: str) -> str:
        return "".join(ch for ch in title.lower().strip() if ch.isalnum())
