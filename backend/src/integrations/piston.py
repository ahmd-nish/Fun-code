"""Code execution — Piston client with local subprocess fallback.

Production: point PISTON_URL at a self-hosted Piston instance on Linux.
Development (macOS): set PISTON_URL=local to run code via subprocess inside
the backend container (Python already installed; no sandboxing).
"""

import asyncio
import os
import tempfile
import time
from dataclasses import dataclass, field

import httpx
import structlog

from src.config.settings import settings

logger = structlog.get_logger()

LANGUAGE_MAP: dict[str, str] = {
    "python": "python",
    "javascript": "javascript",
    "typescript": "typescript",
    "java": "java",
    "cpp": "c++",
    "c": "c",
    "go": "go",
    "ruby": "ruby",
    "rust": "rust",
}

VERSION_MAP: dict[str, str] = {
    "python": "3.10.0",
    "javascript": "18.15.0",
    "typescript": "5.0.3",
    "java": "15.0.2",
    "cpp": "10.2.0",
    "c": "10.2.0",
    "go": "1.16.2",
    "ruby": "3.0.1",
    "rust": "1.50.0",
}

# subprocess command for each language (dev local executor)
LOCAL_CMD: dict[str, list[str]] = {
    "python": ["python3", "{file}"],
    "javascript": ["node", "{file}"],
    "ruby": ["ruby", "{file}"],
}

LOCAL_EXT: dict[str, str] = {
    "python": ".py",
    "javascript": ".js",
    "ruby": ".rb",
}


@dataclass
class PistonResult:
    stdout: str
    stderr: str
    exit_code: int
    duration_ms: int
    error: str | None = field(default=None)


# ── Local subprocess executor (dev only) ─────────────────────────────────────

async def _run_local(language: str, code: str, stdin: str, timeout: float = 10.0) -> PistonResult:
    """Run code via subprocess inside the container. No sandboxing — dev only."""
    ext = LOCAL_EXT.get(language, ".py")
    cmd_template = LOCAL_CMD.get(language)

    if not cmd_template:
        return PistonResult(
            stdout="", stderr=f"Language '{language}' not supported in local executor.",
            exit_code=1, duration_ms=0,
        )

    with tempfile.NamedTemporaryFile(suffix=ext, mode="w", delete=False) as f:
        f.write(code)
        tmp_path = f.name

    cmd = [c.replace("{file}", tmp_path) for c in cmd_template]
    t0 = time.monotonic()
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdin_bytes = stdin.encode() if stdin else b""
        try:
            raw_out, raw_err = await asyncio.wait_for(
                proc.communicate(stdin_bytes), timeout=timeout
            )
        except asyncio.TimeoutError:
            proc.kill()
            return PistonResult(
                stdout="", stderr="Execution timed out.", exit_code=-1,
                duration_ms=int(timeout * 1000),
            )
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        return PistonResult(
            stdout=raw_out.decode(errors="replace"),
            stderr=raw_err.decode(errors="replace"),
            exit_code=proc.returncode or 0,
            duration_ms=elapsed_ms,
        )
    except Exception as exc:
        return PistonResult(
            stdout="", stderr="", exit_code=-1, duration_ms=0,
            error=f"Local executor error: {exc}",
        )
    finally:
        os.unlink(tmp_path)


# ── Piston HTTP client ────────────────────────────────────────────────────────

class PistonClient:
    def __init__(self, base_url: str, timeout: float = 30.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._use_local = base_url.lower() in ("local", "")

    async def execute(
        self,
        language: str,
        code: str,
        stdin: str = "",
        version: str | None = None,
    ) -> PistonResult:
        if self._use_local:
            logger.debug("piston_local", language=language)
            return await _run_local(language, code, stdin)

        piston_lang = LANGUAGE_MAP.get(language, language)
        piston_ver = version or VERSION_MAP.get(language, "*")

        payload = {
            "language": piston_lang,
            "version": piston_ver,
            "files": [{"name": "main", "content": code}],
            "stdin": stdin,
            "run_timeout": 10000,
            "compile_timeout": 15000,
            "compile_memory_limit": -1,
            "run_memory_limit": -1,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                t0 = time.monotonic()
                response = await client.post(
                    f"{self._base_url}/api/v2/execute", json=payload
                )
                elapsed_ms = int((time.monotonic() - t0) * 1000)
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException:
            return PistonResult(
                stdout="", stderr="", exit_code=-1,
                duration_ms=int(self._timeout * 1000),
                error="Execution timed out.",
            )
        except httpx.HTTPStatusError as exc:
            return PistonResult(
                stdout="", stderr="", exit_code=-1, duration_ms=0,
                error=f"Piston HTTP error: {exc.response.status_code}",
            )
        except Exception as exc:
            return PistonResult(
                stdout="", stderr="", exit_code=-1, duration_ms=0,
                error=f"Piston error: {exc}",
            )

        run = data.get("run", {})
        compile_ = data.get("compile", {})

        stderr = run.get("stderr", "") or ""
        if compile_.get("code", 0) != 0:
            stderr = (compile_.get("stderr", "") or "") + stderr

        return PistonResult(
            stdout=run.get("stdout", "") or "",
            stderr=stderr,
            exit_code=run.get("code", -1) if run.get("code") is not None else -1,
            duration_ms=elapsed_ms,
        )

    async def list_runtimes(self) -> list[dict]:
        if self._use_local:
            return [{"language": lang, "version": "local"} for lang in LOCAL_CMD]
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{self._base_url}/api/v2/runtimes")
            response.raise_for_status()
            return response.json()


piston_client = PistonClient(base_url=settings.PISTON_URL)
