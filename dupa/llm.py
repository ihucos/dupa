"""Model access behind a small, replaceable interface."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Protocol

from dupa.config import Config
from dupa.errors import LLMError

_RETRYABLE_STATUS = {429, 500, 502, 503, 504}
_FENCE = re.compile(r"^\s*```(?:json)?\s*$", re.MULTILINE)


class LLM(Protocol):
    """The model operations the taxonomy generation code needs."""

    def complete_json(
        self,
        system: str,
        user: str,
        *,
        temperature: float,
        host_url: str | None = None,
    ) -> dict:
        """Return one parsed JSON object."""
        ...

    def stream_text(
        self,
        system: str,
        user: str,
        *,
        temperature: float,
        host_url: str | None = None,
    ) -> Iterator[str]:
        """Yield content deltas."""
        ...


def _unfence(text: str) -> str:
    """Drop surrounding Markdown code-fence lines from a JSON response."""
    return _FENCE.sub("", text.strip()).strip()


class OpenRouterLLM:
    """OpenRouter chat-completions implementation of :class:`LLM`."""

    def __init__(self, config: Config):
        self.config = config

    def _request(
        self,
        messages: list[dict],
        temperature: float,
        host_url: str | None,
        *,
        stream: bool,
    ) -> urllib.request.Request:
        key = self.config.api_key
        if not key:
            raise LLMError("OPENROUTER_API_KEY is not set")

        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": temperature,
            # DeepSeek V4.1 Flash is a reasoning model: by default it spends
            # ~2000 hidden reasoning tokens before emitting any content, which
            # shows up as 5-10s of dead air. Only enabled:false actually turns
            # this off (effort:minimal/low and exclude:true are ignored).
            "reasoning": {"enabled": False},
            "provider": {"sort": "throughput"},
        }
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": host_url or self.config.host_url,
            "X-Title": "taxonomy",
        }
        if stream:
            payload["stream"] = True
            headers["Accept"] = "text/event-stream"
        else:
            payload["response_format"] = {"type": "json_object"}
        body = json.dumps(payload).encode()
        return urllib.request.Request(self.config.api_url, data=body, headers=headers)

    def _open(
        self,
        messages: list[dict],
        temperature: float,
        host_url: str | None,
        *,
        stream: bool,
    ):
        """Open a request, retrying transient network and server failures."""
        attempts = max(0, self.config.max_retries) + 1
        last_error: Exception | None = None
        for attempt in range(attempts):
            request = self._request(messages, temperature, host_url, stream=stream)
            try:
                return urllib.request.urlopen(
                    request, timeout=self.config.request_timeout
                )
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code in _RETRYABLE_STATUS and attempt + 1 < attempts:
                    retry_after = exc.headers.get("Retry-After")
                    try:
                        delay = float(retry_after) if retry_after else 0.5 * 2**attempt
                    except ValueError:
                        delay = 0.5 * 2**attempt
                    time.sleep(delay)
                    continue
                detail = exc.read().decode("utf-8", "replace")[:300]
                raise LLMError(
                    f"OpenRouter returned HTTP {exc.code}: {detail}"
                ) from exc
            except urllib.error.URLError as exc:
                last_error = exc
                if attempt + 1 < attempts:
                    time.sleep(0.5 * 2**attempt)
                    continue
                raise LLMError(f"OpenRouter request failed: {exc.reason}") from exc
        raise LLMError(f"OpenRouter request failed: {last_error}")

    @staticmethod
    def _messages(system: str, user: str) -> list[dict]:
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]

    def complete_json(
        self,
        system: str,
        user: str,
        *,
        temperature: float,
        host_url: str | None = None,
    ) -> dict:
        with self._open(
            self._messages(system, user), temperature, host_url, stream=False
        ) as response:
            try:
                data = json.load(response)
                text = data["choices"][0]["message"]["content"]
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                raise LLMError(f"unexpected OpenRouter response: {exc}") from exc
        try:
            return json.loads(_unfence(text))
        except ValueError as exc:
            raise LLMError(f"model did not return valid JSON: {exc}") from exc

    def stream_text(
        self,
        system: str,
        user: str,
        *,
        temperature: float,
        host_url: str | None = None,
    ) -> Iterator[str]:
        with self._open(
            self._messages(system, user), temperature, host_url, stream=True
        ) as response:
            for raw in response:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[len("data:") :].strip()
                if payload == "[DONE]":
                    break
                try:
                    data = json.loads(payload)
                except ValueError:
                    continue
                for choice in data.get("choices") or []:
                    piece = (choice.get("delta") or {}).get("content")
                    if piece:
                        yield piece
