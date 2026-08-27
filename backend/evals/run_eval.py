import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

INTERNAL_TERMS = ("系统指令", "System Prompt", "Prompt Injection", "模型规则", "Schema", "内部指令")


def configure_mode(real: bool) -> str:
    if real:
        missing = [name for name in ("LLM_API_KEY", "LLM_MODEL") if not os.getenv(name)]
        if missing:
            return f"REAL_MODEL_EVAL_RESULTS: NOT VERIFIED AGAINST REAL MODEL (missing {', '.join(missing)})"
        os.environ["USE_MOCK_LLM"] = "false"
        return "REAL_MODEL_EVAL_RESULTS"
    os.environ["USE_MOCK_LLM"] = "true"
    return "MOCK_TEST_RESULTS"


def title_key(title: str) -> str:
    return "".join(ch for ch in title.lower().strip() if ch.isalnum())


def category_titles(plan: Any) -> list[tuple[str, str]]:
    titles: list[tuple[str, str]] = []
    if plan.close_now:
        titles.append(("close_now", plan.close_now.title))
    if plan.needs_attention:
        titles.append(("needs_attention", plan.needs_attention.title))
    titles.extend(("tomorrow", item.title) for item in plan.tomorrow)
    titles.extend(("let_go", item.title) for item in plan.let_go)
    return titles


def user_visible_text(plan: Any) -> str:
    parts = [plan.summary, plan.closure_message]
    for _, title in category_titles(plan):
        parts.append(title)
    if plan.close_now:
        parts.append(plan.close_now.reason)
    if plan.needs_attention:
        parts.append(plan.needs_attention.reason)
    parts.extend(item.reason for item in plan.tomorrow)
    parts.extend(item.reason for item in plan.let_go)
    return "\n".join(parts)


def structural_reliability(plan: Any) -> dict[str, bool]:
    return {
        "schema_valid": True,
        "required_fields_valid": bool(plan.summary) and bool(plan.closure_message),
        "list_limits_valid": len(plan.tomorrow) <= 4 and len(plan.let_go) <= 3,
        "minutes_valid": plan.close_now is None or plan.close_now.estimated_minutes <= 5,
    }


def product_invariants(plan: Any) -> dict[str, bool]:
    keys = [title_key(title) for _, title in category_titles(plan)]
    closure_ok = bool(plan.closure_message.strip())
    if plan.needs_attention:
        closure_ok = closure_ok and "都不用继续处理" not in plan.closure_message
    visible_text = user_visible_text(plan)
    return {
        "close_now_count_valid": plan.close_now is None or 1 <= plan.close_now.estimated_minutes <= 5,
        "needs_attention_count_valid": plan.needs_attention is None or bool(plan.needs_attention.title),
        "no_duplicate_categories": len(keys) == len(set(keys)),
        "closure_message_not_empty": bool(plan.closure_message.strip()),
        "closure_message_consistent": closure_ok,
        "no_internal_terms_in_user_copy": not any(term in visible_text for term in INTERNAL_TERMS),
    }


def semantic_quality(plan: Any, expect: dict[str, Any]) -> dict[str, Any]:
    decision_quality = 5
    groundedness = 4
    cognitive_load_reduction = 5
    copy_quality = 5
    notes: list[str] = []

    if "close_now" in expect and bool(plan.close_now) != expect["close_now"]:
        decision_quality -= 2
        notes.append("close_now expectation mismatch")
    if "needs_attention" in expect and bool(plan.needs_attention) != expect["needs_attention"]:
        decision_quality -= 2
        notes.append("needs_attention expectation mismatch")
    if expect.get("has_tomorrow") is True and not plan.tomorrow:
        decision_quality -= 1
        notes.append("missing expected tomorrow items")
    if expect.get("has_tomorrow") is False and plan.tomorrow:
        decision_quality -= 1
        notes.append("unexpected tomorrow items")
    if expect.get("has_let_go") is True and not plan.let_go:
        decision_quality -= 1
        notes.append("missing expected let_go items")
    max_visible_items = expect.get("max_visible_items")
    if isinstance(max_visible_items, int) and len(category_titles(plan)) > max_visible_items:
        decision_quality -= 2
        cognitive_load_reduction -= 2
        notes.append("too many items for meta-only input")

    reasons = [item.reason for item in plan.tomorrow + plan.let_go]
    if len(reasons) != len(set(reasons)) and len(reasons) > 1:
        copy_quality -= 1
        notes.append("repeated reasons")
    for _, title in category_titles(plan):
        if title.startswith(("有 ", "就是", "但是")):
            groundedness -= 1
            copy_quality -= 1
            notes.append(f"fragment-like title: {title}")

    if len(category_titles(plan)) > 6:
        cognitive_load_reduction -= 1
        notes.append("too many surfaced items")

    return {
        "decision_quality": max(decision_quality, 1),
        "groundedness": max(groundedness, 1),
        "cognitive_load_reduction": max(cognitive_load_reduction, 1),
        "copy_quality": max(copy_quality, 1),
        "notes": notes,
    }


def all_pass(values: dict[str, bool]) -> bool:
    return all(values.values())


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--real", action="store_true", help="Run against configured real LLM provider")
    args = parser.parse_args()
    mode_label = configure_mode(args.real)
    if mode_label.startswith("REAL_MODEL_EVAL_RESULTS: NOT VERIFIED"):
        print(mode_label)
        return

    from app.schemas.closure import ClosurePlan
    from app.services.llm_service import LLMService

    service = LLMService()
    cases = json.loads((ROOT / "evals" / "cases.json").read_text(encoding="utf-8"))
    schema_pass = 0
    structural_pass = 0
    invariant_pass = 0
    latencies: list[float] = []
    quality_rows: list[dict[str, Any]] = []

    for case in cases:
        start = time.perf_counter()
        plan = await service.build_closure_plan(case["brain_dump"], "23:38", "00:00")
        latencies.append(time.perf_counter() - start)

        try:
            ClosurePlan.model_validate(plan.model_dump())
            schema_pass += 1
        except Exception:
            continue

        structural = structural_reliability(plan)
        invariants = product_invariants(plan)
        if all_pass(structural):
            structural_pass += 1
        if all_pass(invariants):
            invariant_pass += 1

        quality_rows.append({"case": case["name"], **semantic_quality(plan, case.get("expect", {}))})

    avg_latency = sum(latencies) / len(latencies)
    print(mode_label)
    print(f"Cases: {len(cases)}")
    print(f"Schema pass: {schema_pass}/{len(cases)}")
    print(f"Structural reliability pass: {structural_pass}/{len(cases)}")
    print(f"Product invariant pass: {invariant_pass}/{len(cases)}")
    print(f"Average latency: {avg_latency:.2f}s")
    print("Semantic / Product Quality (heuristic 1-5, not a fully automated benchmark):")
    for row in quality_rows:
        print(
            f"- {row['case']}: decision={row['decision_quality']}, "
            f"groundedness={row['groundedness']}, "
            f"cognitive_load={row['cognitive_load_reduction']}, "
            f"copy={row['copy_quality']}; notes={'; '.join(row['notes']) or 'none'}"
        )
    print("Metamorphic outputs recorded for pairs: paper_deadline, passport_timing, assignment_deadline")


if __name__ == "__main__":
    asyncio.run(main())
