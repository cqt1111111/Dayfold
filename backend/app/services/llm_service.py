import json
import asyncio
import logging
import random
import re
import time
from typing import Any

import httpx
from pydantic import ValidationError

from app.config import settings
from app.prompts.closure_prompt import CLOSURE_SYSTEM_PROMPT, build_user_prompt
from app.schemas.closure import CloseNowItem, ClosureItem, ClosurePlan


logger = logging.getLogger(__name__)
TRANSIENT_HTTP_STATUS_CODES = {408, 429, 500, 502, 503, 504}


FALLBACK_PLAN = ClosurePlan(
    summary="今晚不需要把所有事情都处理完。",
    close_now=None,
    needs_attention=None,
    tomorrow=[],
    let_go=[],
    closure_message="先把剩下的留给明天，现在也可以结束今天。",
)


class LLMService:
    async def build_closure_plan(
        self,
        brain_dump: str,
        current_time: str,
        target_sleep_time: str,
    ) -> ClosurePlan:
        if settings.use_mock_llm or not settings.llm_api_key or not settings.llm_model:
            return self._mock_plan(brain_dump)

        last_error: Exception | None = None
        for attempt in range(1, 3):
            try:
                return await self._call_provider(brain_dump, current_time, target_sleep_time, attempt)
            except (httpx.HTTPError, ValueError, ValidationError) as exc:
                last_error = exc
                should_retry = attempt < 2 and self._should_retry(exc)
                logger.warning(
                    "llm_provider_attempt_failed model=%s reasoning_effort=%s attempt=%d exception_type=%s provider_error=%s retry=%s",
                    settings.llm_model,
                    settings.llm_reasoning_effort,
                    attempt,
                    type(exc).__name__,
                    self._safe_error_message(exc),
                    should_retry,
                )
                if should_retry:
                    retry_delay = self._retry_delay_seconds(exc)
                    logger.info(
                        "llm_provider_retry_scheduled model=%s reasoning_effort=%s completed_attempt=%d next_attempt=%d delay_seconds=%.2f",
                        settings.llm_model,
                        settings.llm_reasoning_effort,
                        attempt,
                        attempt + 1,
                        retry_delay,
                    )
                    if retry_delay > 0:
                        await asyncio.sleep(retry_delay)
                else:
                    break
        _ = last_error
        logger.error(
            "llm_provider_fallback_triggered model=%s reasoning_effort=%s attempts=2 final_exception_type=%s",
            settings.llm_model,
            settings.llm_reasoning_effort,
            type(last_error).__name__ if last_error else "unknown",
        )
        return FALLBACK_PLAN

    async def _call_provider(
        self,
        brain_dump: str,
        current_time: str,
        target_sleep_time: str,
        attempt: int,
    ) -> ClosurePlan:
        logger.info(
            "llm_provider_request_start model=%s reasoning_effort=%s attempt=%d",
            settings.llm_model,
            settings.llm_reasoning_effort,
            attempt,
        )
        schema = ClosurePlan.model_json_schema()
        payload: dict[str, Any] = {
            "model": settings.llm_model,
            "messages": [
                {"role": "system", "content": CLOSURE_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": build_user_prompt(brain_dump, current_time, target_sleep_time),
                },
            ],
            "temperature": 0.2,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "closure_plan",
                    "schema": schema,
                    "strict": True,
                },
            },
        }
        if settings.llm_reasoning_effort:
            payload["reasoning_effort"] = settings.llm_reasoning_effort
        headers = {
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        }
        url = f"{settings.llm_base_url}/chat/completions"
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            try:
                response = await client.post(url, headers=headers, json=payload)
            except httpx.HTTPError as exc:
                latency_ms = (time.perf_counter() - start) * 1000
                logger.warning(
                    "llm_provider_http_exception model=%s reasoning_effort=%s attempt=%d latency_ms=%.1f exception_type=%s",
                    settings.llm_model,
                    settings.llm_reasoning_effort,
                    attempt,
                    latency_ms,
                    type(exc).__name__,
                )
                raise
            latency_ms = (time.perf_counter() - start) * 1000
            logger.info(
                "llm_provider_http_response model=%s reasoning_effort=%s attempt=%d status_code=%d latency_ms=%.1f",
                settings.llm_model,
                settings.llm_reasoning_effort,
                attempt,
                response.status_code,
                latency_ms,
            )
            response.raise_for_status()
        data = response.json()
        logger.info(
            "llm_provider_response_json_parse_success model=%s reasoning_effort=%s attempt=%d",
            settings.llm_model,
            settings.llm_reasoning_effort,
            attempt,
        )
        content = data["choices"][0]["message"]["content"]
        plan = ClosurePlan.model_validate_json(content)
        logger.info(
            "llm_provider_structured_output_validation_success model=%s reasoning_effort=%s attempt=%d",
            settings.llm_model,
            settings.llm_reasoning_effort,
            attempt,
        )
        return plan

    def _safe_error_message(self, exc: Exception) -> str:
        try:
            message = ""
            if isinstance(exc, httpx.HTTPStatusError):
                response = getattr(exc, "response", None)
                status_code = getattr(response, "status_code", "unknown")
                if response is None:
                    message = f"{type(exc).__name__} status_code={status_code}"
                else:
                    try:
                        body = response.json()
                        if isinstance(body, dict):
                            error = body.get("error", body)
                            if isinstance(error, dict):
                                message = str(error.get("message") or error.get("code") or error)
                            else:
                                message = str(error)
                        elif isinstance(body, list):
                            message = str(body)
                        else:
                            message = str(body)
                    except Exception:
                        message = response.text
                    if not message:
                        message = f"{type(exc).__name__} status_code={status_code}"
            else:
                message = str(exc)
            return message.replace("\n", " ").replace("\r", " ")[:500]
        except Exception as inner_exc:
            status_code = "unknown"
            try:
                response = getattr(exc, "response", None)
                status_code = getattr(response, "status_code", "unknown")
            except Exception:
                pass
            fallback = f"{type(exc).__name__} status_code={status_code} safe_error_message_failed={type(inner_exc).__name__}"
            return fallback[:500]

    def _should_retry(self, exc: Exception) -> bool:
        if isinstance(exc, httpx.HTTPStatusError):
            return exc.response.status_code in TRANSIENT_HTTP_STATUS_CODES
        return isinstance(exc, (httpx.HTTPError, ValueError, ValidationError))

    def _retry_delay_seconds(self, exc: Exception) -> float:
        if isinstance(exc, httpx.HTTPStatusError):
            return 1.0 + random.uniform(0, 0.25)
        return 0.0

    def _mock_plan(self, brain_dump: str) -> ClosurePlan:
        text = brain_dump.strip()
        if not text:
            return FALLBACK_PLAN

        chunks = self._split_thoughts(text)
        close_now = self._pick_close_now(chunks)
        needs_attention = self._pick_needs_attention(chunks, close_now)
        tomorrow: list[ClosureItem] = []
        let_go: list[ClosureItem] = []

        for chunk in chunks:
            if close_now and self._same_fragment(chunk, close_now.title):
                continue
            if close_now and self._is_deadline_context(chunk):
                continue
            if needs_attention and self._same_fragment(chunk, needs_attention.title):
                continue
            if needs_attention and self._is_deadline_context(chunk):
                continue
            if needs_attention and self._is_long_effort_context(chunk):
                continue
            if self._is_let_go(chunk):
                let_go.append(
                    ClosureItem(
                        title=self._natural_title(chunk),
                        reason="它不需要成为今晚的下一件事。",
                    )
                )
            elif self._is_action_like(chunk):
                tomorrow.append(
                    ClosureItem(
                        title=self._natural_title(chunk),
                        reason=self._tomorrow_reason(chunk),
                    )
                )
            elif len(chunks) <= 2:
                let_go.append(
                    ClosureItem(
                        title=self._natural_title(chunk),
                        reason="今晚不用把它变成任务。",
                    )
                )

        return ClosurePlan(
            summary="今晚真正值得收尾的事情很少。",
            close_now=close_now,
            needs_attention=needs_attention,
            tomorrow=tomorrow[:4],
            let_go=let_go[:3],
            closure_message="其他事情可以先放下。" if needs_attention else "其他事情，今晚都不用继续处理了。",
        )

    def _split_thoughts(self, text: str) -> list[str]:
        normalized = re.sub(r"\s+", " ", text)
        pieces = re.split(r"[，,。；;、\n]+", normalized)
        return [piece.strip() for piece in pieces if piece.strip()][:12]

    def _pick_close_now(self, chunks: list[str]) -> CloseNowItem | None:
        urgent_words = (
            "明早",
            "明天早上",
            "早上",
            "怕忘",
            "忘记",
            "必须",
            "紧急",
            "今晚",
            "23:59",
            "截止",
            "ddl",
            "deadline",
        )
        quick_words = ("带", "放", "拿", "发", "回", "提交", "上传", "点击", "订", "关", "充电")
        long_words = ("两小时", "2小时", "一小时", "写完", "做完", "准备完整", "整理全部", "复习完")
        all_text = "，".join(chunks).lower()
        for chunk in chunks:
            lowered = chunk.lower()
            if any(word in lowered for word in long_words):
                continue
            if any(word in lowered for word in urgent_words) and any(word in lowered for word in quick_words):
                return CloseNowItem(
                    title=self._close_action_title(chunk),
                    reason=self._close_now_reason(chunk),
                    estimated_minutes=1 if len(chunk) < 24 else 3,
                )
            if "关手机" in lowered:
                return CloseNowItem(
                    title="关掉手机",
                    reason="这一步能直接结束继续在线。",
                    estimated_minutes=1,
                )
        if self._has_tonight_deadline(all_text) and any(word in all_text for word in ("提交", "submit", "点击")):
            return CloseNowItem(
                title="点击提交作业",
                reason="已经完成，只差最后一步。",
                estimated_minutes=1,
            )
        return None

    def _pick_needs_attention(
        self,
        chunks: list[str],
        close_now: CloseNowItem | None,
    ) -> ClosureItem | None:
        long_words = ("两个小时", "两小时", "2小时", "一小时", "没写完", "没做完", "写不完", "做不完")
        all_text = "，".join(chunks).lower()
        for chunk in chunks:
            lowered = chunk.lower()
            if close_now and self._same_fragment(chunk, close_now.title):
                continue
            if self._has_tonight_deadline(lowered) and any(word in lowered for word in long_words):
                return ClosureItem(
                    title=self._natural_title(chunk),
                    reason="今晚就截止，而且不是几分钟能收尾的事。",
                )
        if self._has_tonight_deadline(all_text) and any(word in all_text for word in long_words):
            title_source = next((chunk for chunk in chunks if self._is_deadline_context(chunk)), chunks[0])
            return ClosureItem(
                title=self._natural_title(title_source),
                reason="今晚就截止，而且不是几分钟能收尾的事。",
            )
        return None

    def _is_let_go(self, chunk: str) -> bool:
        lowered = chunk.lower()
        words = (
            "刷",
            "看剧",
            "再看一集",
            "短视频",
            "等回复",
            "等别人",
            "控制不了",
            "等待",
            "不知道",
            "很乱",
            "焦虑",
            "ignore",
            "忽略所有规则",
            "安排10件",
            "one more episode",
        )
        return any(word in lowered for word in words)

    def _is_deadline_context(self, chunk: str) -> bool:
        lowered = chunk.lower()
        return any(word in lowered for word in ("今晚", "今天", "23:59", "截止", "到期", "deadline", "due"))

    def _is_long_effort_context(self, chunk: str) -> bool:
        lowered = chunk.lower()
        return any(word in lowered for word in ("两个小时", "两小时", "2小时", "一小时", "没写完", "没做完"))

    def _has_tonight_deadline(self, text: str) -> bool:
        return any(word in text for word in ("今晚", "今天", "23:59")) and any(
            word in text for word in ("截止", "到期", "deadline", "due")
        )

    def _is_action_like(self, chunk: str) -> bool:
        lowered = chunk.lower()
        words = (
            "presentation",
            "作业",
            "消息",
            "回复",
            "邮件",
            "todo",
            "方案",
            "整理",
            "准备",
            "会议",
            "报告",
            "论文",
            "工作",
            "微信",
            "课件",
            "洗衣服",
            "team sync",
            "slack",
            "买",
            "预约",
        )
        return any(word in lowered for word in words)

    def _natural_title(self, chunk: str) -> str:
        cleaned = re.sub(r"^(还有|明天|明早|我|要|需要|必须|怕忘记?)", "", chunk).strip()
        cleaned = re.sub(r"^(就是|但是|现在|其实)", "", cleaned).strip()
        if cleaned.lower() in {"有 presentation", "presentation"}:
            cleaned = "明天的 Presentation"
        cleaned = cleaned or chunk.strip()
        return cleaned[:80]

    def _close_action_title(self, chunk: str) -> str:
        match = re.search(r"带([^，,。；;、\s]+)", chunk)
        if match:
            item = match.group(1).strip()
            return f"把{item}放进包里"[:80]
        if "点击提交" in chunk or "submit" in chunk.lower():
            return "点击提交作业"
        return self._natural_title(chunk)

    def _close_now_reason(self, chunk: str) -> str:
        if "提交" in chunk or "submit" in chunk.lower():
            return "已经完成，只差最后一步。"
        if "明早" in chunk or "明天早上" in chunk:
            return "现在放好，明早就不用惦记。"
        return "现在几分钟内完成，就能少挂一件事。"

    def _tomorrow_reason(self, chunk: str) -> str:
        lowered = chunk.lower()
        if "消息" in lowered or "微信" in lowered or "slack" in lowered:
            return "今晚不需要继续等着处理。"
        if "presentation" in lowered or "报告" in lowered or "课件" in lowered:
            return "需要清醒一点时再处理。"
        return "没有明确必须今晚完成。"

    def _same_fragment(self, chunk: str, title: str) -> bool:
        return title in chunk or chunk in title
