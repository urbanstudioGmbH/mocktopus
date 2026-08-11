from __future__ import annotations

import hashlib
import json
import secrets
import time
from dataclasses import dataclass
from typing import Any, Protocol


def stable_digest(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def stable_seed(value: Any, default_seed: int) -> int:
    return int(stable_digest({"request": value, "default_seed": default_seed})[:16], 16)


class RuntimeProvider(Protocol):
    def request_id(self, digest: str) -> str: ...
    def completion_id(self, digest: str) -> str: ...
    def tool_call_id(self, digest: str, index: int) -> str: ...
    def created(self, digest: str) -> int: ...


@dataclass(frozen=True, slots=True)
class DefaultRuntimeProvider:
    deterministic: bool = False

    def _suffix(self, digest: str, length: int = 24) -> str:
        return digest[:length] if self.deterministic else secrets.token_urlsafe(18)[:length]

    def request_id(self, digest: str) -> str:
        return f"req_cuttlefish_{self._suffix(digest)}"

    def completion_id(self, digest: str) -> str:
        return f"chatcmpl-cuttlefish_{self._suffix(digest)}"

    def tool_call_id(self, digest: str, index: int) -> str:
        suffix = stable_digest({"digest": digest, "index": index})
        return f"call_mock_{self._suffix(suffix, 20)}"

    def created(self, digest: str) -> int:
        if self.deterministic:
            return 1_700_000_000 + int(digest[:8], 16) % 100_000_000
        return int(time.time())
