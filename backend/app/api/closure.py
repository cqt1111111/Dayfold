from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.closure import (
    ClosureAnalyzeRequest,
    ClosureAnalyzeResponse,
    ClosureCompleteRequest,
    ClosureCompleteResponse,
)
from app.services.closure_service import ClosureService


router = APIRouter(prefix="/api/v1/closure", tags=["closure"])
service = ClosureService()


@router.post("/analyze", response_model=ClosureAnalyzeResponse)
async def analyze(request: ClosureAnalyzeRequest, db: Session = Depends(get_db)) -> ClosureAnalyzeResponse:
    return await service.analyze(request, db)


@router.post("/{session_id}/complete", response_model=ClosureCompleteResponse)
def complete(
    session_id: UUID,
    request: ClosureCompleteRequest,
    db: Session = Depends(get_db),
) -> ClosureCompleteResponse:
    return service.complete(session_id, request.completed, db)


@router.get("/{session_id}")
def get_session(session_id: UUID, db: Session = Depends(get_db)) -> dict:
    return service.get_session(session_id, db)
