"""Structured logging and secret sanitization utilities."""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import structlog

_SECRET_PATTERNS = [
    re.compile(r"(sk-[A-Za-z0-9_\-]{12,})"),
    re.compile(r"(Bearer\s+[A-Za-z0-9\-._~+/]+=*)", re.IGNORECASE),
    re.compile(r"(api[_-]?key[\"']?\s*[:=]\s*[\"']?)([^\"'\s,}]+)", re.IGNORECASE),
    re.compile(r"(api[_-]?secret[\"']?\s*[:=]\s*[\"']?)([^\"'\s,}]+)", re.IGNORECASE),
    re.compile(r"(token[\"']?\s*[:=]\s*[\"']?)([A-Za-z0-9\-._]{20,})", re.IGNORECASE),
]


def sanitize_text(value: str) -> str:
    """Redact potential API keys, JWTs, or bearer tokens from log strings."""
    result = value
    for idx, pattern in enumerate(_SECRET_PATTERNS):
        if idx in (0, 1):
            result = pattern.sub("[REDACTED]", result)
        else:
            result = pattern.sub(r"\1[REDACTED]", result)
    return result


def _sanitize_value(value: Any) -> Any:
    """Recursively sanitize dicts, lists, and strings before logging."""
    if isinstance(value, str):
        return sanitize_text(value)
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for k, v in value.items():
            key_lower = str(k).lower()
            if any(secret_key in key_lower for secret_key in ("secret", "api_key", "password", "token")):
                if key_lower not in ("max_tokens", "prompt_tokens", "completion_tokens", "total_tokens", "turn_count"):
                    sanitized[k] = "[REDACTED]"
                    continue
            sanitized[k] = _sanitize_value(v)
        return sanitized
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value]
    return value


def _scrub_secrets_processor(
    _logger: Any, _method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    """Structlog processor that redacts secrets across all event fields."""
    return _sanitize_value(event_dict)


def configure_logging(log_level: str = "INFO", json_logs: bool = False) -> None:
    """Configure structured logging for backend API and LiveKit agent worker."""
    level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(level=level, format="%(message)s")

    renderer: structlog.types.Processor = (
        structlog.processors.JSONRenderer()
        if json_logs
        else structlog.dev.ConsoleRenderer(colors=False)
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _scrub_secrets_processor,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger."""
    return structlog.get_logger(name)


class ConversationAuditLogger:
    """Writes sanitized structured conversation events to JSONL for inspection."""

    def __init__(self, log_dir: Path) -> None:
        self.log_dir = log_dir
        self.log_file = log_dir / "conversations.jsonl"
        self._logger = get_logger("audit")

    def log_event(
        self,
        *,
        conversation_id: str,
        event_type: str,
        language: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        """Persist a sanitized audit event and emit structured log entry."""
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "conversation_id": conversation_id,
            "event_type": event_type,
            "language": language,
            "payload": _sanitize_value(payload or {}),
        }
        self._logger.info(
            "conversation_event",
            conversation_id=conversation_id,
            event_type=event_type,
            language=language,
            **({"details": record["payload"]} if record["payload"] else {}),
        )
        try:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            with self.log_file.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError as exc:
            self._logger.warning("audit_log_write_failed", error=str(exc))
