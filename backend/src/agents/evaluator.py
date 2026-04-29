"""Evaluator v0 — post-session feedback agent.

Takes a completed session's event stream + final code and produces a structured
evaluation report using Claude claude-opus-4-6 with adaptive thinking.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

import anthropic
import structlog

from src.config.settings import settings
from src.repositories.problem_repository import problem_repo
from src.repositories.session_repository import session_repo

logger = structlog.get_logger()

_client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


# ── Behavioral signal extraction ─────────────────────────────────────────────

def _extract_signals(events: list, started_at: datetime, ended_at: datetime | None) -> dict:
    """Compute behavioral signals from raw editor events."""
    total_chars = 0
    paste_count = 0
    mass_delete_count = 0
    idle_start: datetime | None = None
    idle_periods: list[dict] = []
    session_start_ts = started_at.timestamp()

    for ev in events:
        etype = ev.event_type
        ts = ev.ts.timestamp() if hasattr(ev.ts, "timestamp") else 0.0

        if etype == "RAW_CHANGE":
            payload = ev.payload or {}
            for change in payload.get("changes", []):
                text = change.get("text", "")
                total_chars += len(text)

        elif etype == "PASTE_LARGE":
            paste_count += 1

        elif etype == "MASS_DELETE":
            mass_delete_count += 1

        elif etype == "IDLE_START":
            idle_start = ev.ts

        elif etype == "IDLE_END" and idle_start:
            duration = ts - idle_start.timestamp()
            idle_periods.append(
                {
                    "offset_seconds": idle_start.timestamp() - session_start_ts,
                    "duration_seconds": round(duration, 1),
                }
            )
            idle_start = None

    total_idle = sum(p["duration_seconds"] for p in idle_periods)
    session_duration = (
        (ended_at.timestamp() - session_start_ts) if ended_at else 0.0
    )
    active_seconds = max(0.0, session_duration - total_idle)

    # Time to first line of code
    time_to_first = 0.0
    for ev in events:
        if ev.event_type == "RAW_CHANGE":
            time_to_first = ev.ts.timestamp() - session_start_ts
            break

    return {
        "session_duration_minutes": round(session_duration / 60, 1),
        "active_coding_minutes": round(active_seconds / 60, 1),
        "total_chars_typed": total_chars,
        "paste_count": paste_count,
        "mass_delete_count": mass_delete_count,
        "idle_periods": idle_periods,
        "time_to_first_keystroke_seconds": round(time_to_first, 1),
    }


# ── EvaluatorAgent ────────────────────────────────────────────────────────────

class EvaluatorAgent:
    """Generates a structured feedback report for a completed session."""

    OUTPUT_SCHEMA = {
        "type": "object",
        "properties": {
            "overall_score": {"type": "integer", "minimum": 1, "maximum": 10},
            "correctness_score": {"type": "integer", "minimum": 1, "maximum": 10},
            "approach_score": {"type": "integer", "minimum": 1, "maximum": 10},
            "time_management_score": {"type": "integer", "minimum": 1, "maximum": 10},
            "specific_feedback": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "timestamp_offset_seconds": {"type": "number"},
                        "observation": {"type": "string"},
                        "suggestion": {"type": "string"},
                    },
                    "required": ["timestamp_offset_seconds", "observation", "suggestion"],
                    "additionalProperties": False,
                },
            },
            "strengths": {"type": "array", "items": {"type": "string"}},
            "improvements": {"type": "array", "items": {"type": "string"}},
            "verdict": {"type": "string"},
        },
        "required": [
            "overall_score", "correctness_score", "approach_score",
            "time_management_score", "specific_feedback", "strengths",
            "improvements", "verdict",
        ],
        "additionalProperties": False,
    }

    async def evaluate(self, session_id: uuid.UUID, db) -> dict:
        """Run evaluation for the session. Saves report to DB and returns content dict."""
        from src.models.report import ReportStatus

        # Mark report as generating
        report = await session_repo.get_report(db, session_id)
        if not report:
            report = await session_repo.create_report(db, session_id)
        report = await session_repo.update_report(db, report, status=ReportStatus.GENERATING)
        await db.commit()

        try:
            result_dict = await self._run_evaluation(session_id, db)
        except Exception as exc:
            logger.exception("evaluation_failed", session_id=str(session_id), error=str(exc))
            await session_repo.update_report(db, report, status=ReportStatus.ERROR)
            await db.commit()
            raise

        # Save result
        report = await session_repo.update_report(
            db,
            report,
            status=ReportStatus.READY,
            content=result_dict,
            generated_at=datetime.now(timezone.utc),
        )
        await db.commit()
        logger.info("evaluation_complete", session_id=str(session_id))
        return result_dict

    async def _run_evaluation(self, session_id: uuid.UUID, db) -> dict:
        """Load session data, build prompt, call Claude, return parsed JSON."""
        session = await session_repo.get_by_id(db, session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        problem = await problem_repo.get_by_id(db, session.problem_id)
        events = await session_repo.get_events(db, session_id)

        signals = _extract_signals(events, session.started_at, session.ended_at)
        final_code = session.final_code or "(no code submitted)"

        prompt = self._build_prompt(problem, final_code, signals, session.language)

        logger.info(
            "calling_evaluator_llm",
            session_id=str(session_id),
            events_count=len(events),
        )

        response = _client.messages.create(
            model=settings.DEFAULT_MODEL,
            max_tokens=4096,
            thinking={"type": "adaptive"},
            output_config={
                "format": {
                    "type": "json_schema",
                    "schema": self.OUTPUT_SCHEMA,
                }
            },
            messages=[{"role": "user", "content": prompt}],
        )

        # Extract the text block (first text block after any thinking block)
        text = next(b.text for b in response.content if b.type == "text")
        return json.loads(text)

    def _build_prompt(
        self,
        problem,
        final_code: str,
        signals: dict,
        language: str,
    ) -> str:
        problem_info = (
            f"Title: {problem.title}\n"
            f"Difficulty: {problem.difficulty}\n"
            f"Description:\n{problem.description}\n"
        ) if problem else "Problem information unavailable."

        return f"""You are an expert technical interviewer evaluating a coding interview session.

## Problem
{problem_info}

## Candidate's Final Code ({language})
```{language}
{final_code}
```

## Behavioral Signals
- Session duration: {signals['session_duration_minutes']} minutes
- Active coding time: {signals['active_coding_minutes']} minutes
- Total characters typed: {signals['total_chars_typed']}
- Large pastes: {signals['paste_count']}
- Mass deletions: {signals['mass_delete_count']}
- Time to first keystroke: {signals['time_to_first_keystroke_seconds']} seconds
- Idle periods: {json.dumps(signals['idle_periods'], indent=2)}

## Evaluation Task
Provide a brutally honest, specific, timestamped evaluation. Focus on:
1. **Correctness**: Does the solution solve the problem? Are edge cases handled?
2. **Approach**: Algorithm choice, time/space complexity, code quality
3. **Time management**: Pacing, use of available time, when key decisions were made
4. **specific_feedback**: List 3-6 timestamped observations tied to behavioral signals
   - For paste events: flag if large pastes might indicate copying without understanding
   - For idle periods: note what was happening (planning vs stuck)
   - For mass deletes: note course corrections
   - timestamp_offset_seconds should reference when the signal occurred (use idle period offsets)

Be specific and actionable. Do not be sycophantic. If the code is wrong or incomplete, say so clearly.
"""


evaluator = EvaluatorAgent()
