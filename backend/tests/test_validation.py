import pytest
from pydantic import ValidationError

from app.schemas.closure import CloseNowItem, ClosureAnalyzeRequest, ClosurePlan


def test_estimated_minutes_over_five_is_rejected() -> None:
    with pytest.raises(ValidationError):
        CloseNowItem(title="把护照放进包里", reason="明早容易忘。", estimated_minutes=6)


def test_brain_dump_empty_string_is_rejected() -> None:
    with pytest.raises(ValidationError):
        ClosureAnalyzeRequest(brain_dump="", current_time="23:38", target_sleep_time="00:00")


def test_brain_dump_over_500_chars_is_rejected() -> None:
    with pytest.raises(ValidationError):
        ClosureAnalyzeRequest(brain_dump="事" * 501, current_time="23:38", target_sleep_time="00:00")


def test_close_now_null_is_valid() -> None:
    plan = ClosurePlan(
        summary="今晚不需要把所有事情都处理完。",
        close_now=None,
        needs_attention=None,
        tomorrow=[],
        let_go=[],
        closure_message="今天到这里就好。",
    )

    assert plan.close_now is None


def test_needs_attention_is_valid() -> None:
    plan = ClosurePlan(
        summary="这件事今晚不能假装收好。",
        close_now=None,
        needs_attention={
            "title": "今晚截止的论文",
            "reason": "今晚就截止，而且不是几分钟能收尾的事。",
        },
        tomorrow=[],
        let_go=[],
        closure_message="其他事情可以先放下。",
    )

    assert plan.needs_attention is not None
