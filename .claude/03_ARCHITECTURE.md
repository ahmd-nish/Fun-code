# Architecture Plan — MVP

**Principle:** Optimize for iteration speed and observability over premature scalability. Every component should be swappable; the contracts between them matter more than the implementations.

---

## 1. System overview

```
┌───────────────────────────────────────────────────────────────────────┐
│                         BROWSER (candidate)                            │
│                                                                        │
│   ┌──────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐  │
│   │ Problem  │  │   Monaco     │  │  Voice UI    │  │  Transcript │  │
│   │  Panel   │  │   Editor     │  │  (mic/vol)   │  │   Overlay   │  │
│   └──────────┘  └──────┬───────┘  └──────┬───────┘  └─────────────┘  │
│                        │                 │                            │
│                        │   WebSocket     │    WebRTC (LiveKit)        │
└────────────────────────┼─────────────────┼────────────────────────────┘
                         │                 │
         ┌───────────────▼─────────────────▼───────────────┐
         │               SESSION GATEWAY                    │
         │   (FastAPI/Node, stateful per-session)           │
         └───┬──────────┬──────────┬──────────┬─────────────┘
             │          │          │          │
        ┌────▼──┐  ┌───▼────┐  ┌──▼─────┐  ┌─▼──────────┐
        │ Event │  │ Voice  │  │ Code   │  │ Interviewer │
        │ Log   │  │ Pipe   │  │ Runner │  │  Agent      │
        │ (Redis│  │ STT/TTS│  │ (Judge0│  │  (LLM)      │
        │ +PG)  │  │        │  │ )      │  │             │
        └───────┘  └────────┘  └────────┘  └─────────────┘
                                                  │
                                       (async, after session)
                                                  │
                                          ┌───────▼────────┐
                                          │   Evaluator    │
                                          │   Agent (LLM)  │
                                          └───────┬────────┘
                                                  │
                                          ┌───────▼────────┐
                                          │  Report Store  │
                                          │  (Postgres)    │
                                          └────────────────┘
```

---

## 2. Frontend

**Stack**
- Vite + React 18 + TypeScript (already scaffolded).
- Tailwind for styling; no custom design system in v1.
- Monaco editor (via `@monaco-editor/react`).
- LiveKit client SDK for voice (Week 3+).
- TanStack Query for server state; Zustand for session-local UI state.
- Firebase Auth (`firebase` SDK) for authentication — email/password + Google OAuth.

**Key components**
- `InterviewSession`: top-level page, orchestrates the session lifecycle.
- `ProblemPanel`: renders problem statement, examples, constraints.
- `CodeEditor`: Monaco wrapper that emits change events. Handles language mode (Python only v1).
- `VoiceClient`: LiveKit room connection, mic permission flow, audio meters.
- `TranscriptOverlay`: rolling display of STT partials and interviewer utterances.
- `RunPanel`: displays test cases, run button, results.
- `SessionReplay` (post-session): scrubbable timeline synced across code state, voice transcript, runs.

**Editor event streaming**
Monaco exposes `onDidChangeModelContent` with detailed edit operations. Wrap this to emit two streams:

- **Raw events**: every `IModelContentChange` (insert/delete with range and text), sent batched every 200ms.
- **Semantic events**: derived — `PASTE_LARGE` (insertion >50 chars), `MASS_DELETE` (>30 chars removed), `CURSOR_JUMP` (position change >5 lines without corresponding edit), `IDLE_START` (no edit for >3s), `IDLE_END`.

Both streams flow to the backend over a single WebSocket. Every event carries `session_id`, `client_ts`, and `sequence_num`. Server assigns `server_ts` on receipt.

**Voice UI considerations**
- Permission request framed as "to hear you think through the problem."
- Mic meter always visible so candidate knows input is live.
- Visual indicator when interviewer is speaking; candidate can interrupt.
- Subtle indicator when the system detects "thinking aloud" vs "addressing me" — builds trust without being intrusive.

---

## 3. Session Gateway (backend core)

**Stack**
- FastAPI (Python) — aligns with the ML/LLM ecosystem and makes orchestration with voice/agents cleaner. Alternative: Node/Fastify if team prefers.
- Postgres (Supabase or self-hosted) for durable state.
- Redis for session-local state, pub/sub, and event buffering.

**Responsibilities**
- Session lifecycle: create, attach, end, finalize.
- WebSocket endpoint for editor events + chat messages.
- Routes LLM interviewer turns, receives voice pipeline outputs, forwards code context.
- Triggers post-session evaluator job.
- Stripe webhook handler for payment events.

**Per-session state (in Redis)**
- Current code (latest snapshot).
- Last-N edit events (sliding window, ~100 events or 60s).
- Chat/voice transcript so far.
- Interviewer turn queue.
- Timing: started_at, last_candidate_activity, last_interviewer_turn.

**Durable state (in Postgres)**
- `sessions` — user, problem, started_at, ended_at, status, payment_status.
- `events` — append-only, session_id + sequence_num unique. Includes edit events, voice turns, runs.
- `transcripts` — one row per voice turn with speaker, text, start_ts, end_ts, confidence.
- `runs` — code snapshot, test results, stdout/stderr, duration.
- `reports` — generated feedback report JSON + rendered markdown.
- `users` — Firebase UID as primary key, email, display_name. No password stored (Firebase owns credentials).

---

## 4. Voice pipeline

**Transport**
- LiveKit self-hosted or cloud. Handles WebRTC, rooms, media routing.
- Alternative: Pipecat for higher-level orchestration if LiveKit feels too raw.

**STT**
- Deepgram Nova-3 streaming via their SDK.
- Configured for interim results (~150ms first partial).
- VAD (Voice Activity Detection) from Deepgram or Silero as secondary.

**TTS**
- Cartesia Sonic (streaming, ~75ms first byte). Backup: ElevenLabs Flash.
- Fixed voice for v1. No voice cloning or personalization.

**Turn-taking logic** (the hard part)
Implemented as a state machine running in the Session Gateway:

```
States: LISTENING → PROCESSING_CANDIDATE → SHOULD_RESPOND? → SPEAKING → LISTENING

Transitions:
- LISTENING + VAD endpoint + endpoint_classifier.is_end_of_turn:
    → PROCESSING_CANDIDATE
- PROCESSING_CANDIDATE + should_respond_gate.fire():
    → SPEAKING (else → LISTENING)
- SPEAKING + candidate_starts_speaking:
    → interrupt TTS, → LISTENING
- SPEAKING + TTS_finished:
    → LISTENING
```

**Endpoint classifier** — a small fast LLM call on the partial transcript:
- Prompt: "The candidate just said: '{partial}'. Are they done addressing the interviewer, or still thinking? Output: ADDRESSING / THINKING / UNCLEAR."
- Runs on every VAD soft-endpoint (~300ms of silence) before triggering PROCESSING_CANDIDATE.
- Only triggers state transition on ADDRESSING or (UNCLEAR + silence >2s + no typing).

**Should-respond gate**
- Fires the interviewer's turn only when one of:
  - Candidate directly addressed interviewer.
  - Candidate silent >20s AND no typing activity >10s (stuck).
  - Scheduled check-in (once per ~5min max).
  - Candidate's code just failed a run 3 times on same approach.

Default: silent. This inverts typical agent behavior and is the key realism lever.

---

## 5. Interviewer Agent

**Model**
- Claude Haiku or GPT-4o-mini for turn-taking responsiveness.
- Can escalate to Sonnet/GPT-4o for a specific rare turn if needed (e.g., designing a novel follow-up question), but default is the fast model.

**Context assembly (per turn)**
- System prompt: behavior contract (see below).
- Problem statement + expected clarifications + known good solutions.
- Rolling summary of the session so far (compressed after N turns).
- Last 10 voice turns verbatim.
- Current code state (full, since it's small).
- Summary of last 30s of edit events ("candidate wrote initial brute-force approach, deleted it at 04:12, now iterating on hashmap approach").
- Turn instruction: "The candidate just said: X. Respond as the interviewer."

**Behavior contract (system prompt excerpt)**
> You are a technical interviewer at a top tech company. You are not a tutor. You do not praise partial work. You do not volunteer hints. You ask one clarifying question at a time. When the candidate is silent or thinking, you say nothing. You keep responses under 2 sentences unless asked for elaboration. You never say "great question" or "good approach." If the candidate asks for a hint, you may offer one — sparingly — phrased as a clarifying question, not a solution. You track time. If the candidate is significantly stuck (>90s with no progress), you may offer one small nudge. Your job is to evaluate, not to help them succeed.

**Escalation rules**
- If candidate asks "is this right?" → deflect with "what do you think?"
- If candidate falls silent → do not speak for 20s.
- If candidate says something incorrect → do not correct; note it for the evaluator.
- If candidate finishes early → move to follow-up question, then complexity.

---

## 6. Evaluator Agent (post-session, async)

**Model**
- Claude Sonnet or GPT-4o. Quality matters more than latency here; runs take 30–60s.

**Input bundle**
- Full voice transcript with timestamps.
- Full edit event stream.
- All run attempts with results.
- Final code.
- Problem statement + canonical solution + known anti-patterns.

**Output (structured)**
JSON schema, strictly enforced:
```json
{
  "timeline": [
    {"ts": "00:47", "event": "clarified input constraints", "quality": "good"},
    {"ts": "02:14", "event": "began coding without confirming edge cases", "quality": "concern"}
  ],
  "strengths": [
    {"point": "...", "evidence_ts": "...", "evidence_quote": "..."}
  ],
  "weaknesses": [
    {"point": "...", "evidence_ts": "...", "evidence_quote": "...", "severity": "high|med|low"}
  ],
  "next_actions": [
    {"type": "coding_practice", "description": "...", "rationale": "..."},
    {"type": "communication_habit", "description": "...", "rationale": "..."}
  ],
  "overall_signal": "strong_hire | lean_hire | mixed | lean_no_hire | no_hire"
}
```

**Consistency techniques**
- Temperature 0.2.
- Multi-sample N=3 for weakness identification; keep points that appear in ≥2 samples.
- Post-validator: a small LLM call checks that every strength/weakness has a valid `evidence_ts` within the session duration. If not, regenerate.
- Reference against the gold-label test set on every prompt change.

**Rendering**
- JSON → markdown via deterministic template.
- Markdown → HTML for display.
- Clickable timestamps jump to session replay at that moment.

---

## 7. Code execution

**Runner**
- Judge0 self-hosted on a small VM, or hosted Judge0 via RapidAPI for v1.
- Python 3.11 only for launch. Test timeout: 5s per case. Memory cap: 256MB.

**Integration**
- On run button click: client sends code + problem_id to backend.
- Backend submits to Judge0 with problem's test cases.
- Results streamed back with stdout, stderr, pass/fail per case.
- All runs logged to `runs` table with timestamp (used by evaluator as signal).

**Security**
- Judge0 handles the sandbox. We don't execute user code outside it.
- Never pass user code to the LLM as executable — always as text/context.

---

## 8. Data contracts

**Edit event (raw)**
```json
{
  "type": "EDIT_RAW",
  "session_id": "...",
  "sequence": 1423,
  "client_ts": 1712345678.234,
  "change": {
    "range": {"startLineNumber": 4, "startColumn": 12, "endLineNumber": 4, "endColumn": 12},
    "rangeLength": 0,
    "text": "for ",
    "rangeOffset": 67
  }
}
```

**Edit event (semantic)**
```json
{
  "type": "SEMANTIC_EVENT",
  "session_id": "...",
  "sequence": 1424,
  "client_ts": 1712345680.100,
  "kind": "MASS_DELETE",
  "metadata": {"chars_removed": 48, "lines_affected": [3, 4, 5]}
}
```

**Voice turn**
```json
{
  "type": "VOICE_TURN",
  "session_id": "...",
  "speaker": "candidate | interviewer",
  "start_ts": 1712345660.000,
  "end_ts": 1712345665.200,
  "text": "So I'm thinking we use a hashmap to store...",
  "confidence": 0.94
}
```

All events share `session_id` and `sequence`. `sequence` is monotonic per session and assigned by the gateway on receipt. All timestamps are Unix seconds (float).

---

## 9. Latency budget

Target: **p50 ≤ 800ms** end-to-end (candidate stops speaking → interviewer's first TTS byte audible).

| Stage | p50 target | Notes |
|---|---|---|
| Client mic → STT server | ~50ms | depends on user network |
| STT: speech → final transcript | ~200ms | streaming, interim → final |
| Endpoint classifier (small LLM) | ~100ms | Haiku / GPT-4o-mini |
| Should-respond gate (logic only) | <10ms | |
| Interviewer LLM first token | ~200ms | fast model; may need prompt trimming |
| TTS: text → first audio byte | ~75ms | Cartesia Sonic |
| Audio transport to client | ~50ms | WebRTC |
| **Total** | **~685ms** | leaves margin for jitter |

Instrument every stage from day one. Dashboard (simple — Grafana or even a custom page) showing p50/p95 per stage per session. Regressions block release.

---

## 10. Evaluation infrastructure

**Gold-label test set** (built progressively)
- Each entry: full session bundle (events, transcript, runs, final code) + manually-written ideal feedback report.
- Start with 5 by end of Week 2, grow to 10 by Week 5, 20 by Week 8.
- Every prompt change to interviewer or evaluator reruns against this set.
- Metric: weakness-overlap with the gold label (target ≥70%).

**Sycophancy rubric** (for interviewer)
- 10 scripted candidate behaviors (partial correct, wrong confident, stuck silent, etc.).
- For each, manually score: did the interviewer behave in-character? 0/1 per rubric item.
- Target ≥8/10 before releasing any interviewer prompt change.

**Regression log**
- Markdown file tracking every case where a change made output worse.
- Reviewed weekly.

---

## 11. Deployment

**v1 stack** (cheapest path that works)
- Frontend: Vercel.
- Backend API + session gateway: Fly.io or Railway (single region, US-east for now).
- Postgres: Supabase or Neon.
- Redis: Upstash.
- LiveKit: LiveKit Cloud (managed) for v1; self-host later if economics demand.
- Judge0: hosted via RapidAPI for v1; self-host once we hit volume.
- Monitoring: Sentry for errors; Axiom or Grafana Cloud for metrics.

**Secrets management** — Vercel env vars + Fly.io secrets. No hardcoded keys.

---

## 12. Key technical risks and mitigations

| Risk | Mitigation |
|---|---|
| Voice latency exceeds budget on real networks | Measure from Week 3. Pipeline components swappable. Fall back to text if needed. |
| Interviewer becomes sycophantic after prompt "improvements" | Sycophancy rubric runs on every change. Regressions block merge. |
| Evaluator output is inconsistent | Structured JSON schema, multi-sample voting, gold-label regression. |
| WebSocket + WebRTC connection instability | Auto-reconnect with session resumption. Persist events client-side as fallback. |
| Judge0 outages or rate limits | Self-host as backup. Cache test-case results where deterministic. |
| LLM provider outages | Keep interviewer model provider-agnostic behind an interface. Support Anthropic + OpenAI. |
| Cost runaway on heavy users | Hard per-session token/time caps. Alert on anomalies. |

---

## 13. What's explicitly not in this architecture (yet)

- Multi-region deployment. Single region until latency demands otherwise.
- A/B testing infrastructure. Too early; decisions made on small-N qualitative data.
- Fine-tuned models. Prompt engineering first; fine-tune only after prompt ceiling is proven.
- Mobile clients. Web only.
- Real-time collaboration features. Single candidate, single interviewer.
- Admin dashboard. Manual DB queries + a few scripts for v1.

---

## 14. Auth architecture — Firebase

**Why Firebase Auth over custom JWT:**
- 50,000 MAU free (vs building and maintaining auth from scratch).
- Email/password + Google OAuth + magic link all supported from one SDK.
- Firebase issues JWTs; FastAPI backend verifies them with `firebase-admin` — zero custom token logic.

**Flow:**
1. User signs in via Firebase on the frontend (`signInWithEmailAndPassword` or `signInWithPopup`).
2. Firebase returns an ID token (JWT).
3. Every API request sends `Authorization: Bearer <firebase_id_token>`.
4. FastAPI dependency calls `firebase_admin.auth.verify_id_token(token)` → returns decoded claims (uid, email).
5. Backend upserts a local `users` row keyed on `firebase_uid` on first verified request.

**No `hashed_password` in our DB.** Firebase owns credentials entirely.

**Backend dependency (replaces current JWT logic):**
```python
# src/dependencies/auth.py
async def get_current_user(token: HTTPAuthorizationCredentials = Depends(HTTPBearer())):
    decoded = firebase_admin.auth.verify_id_token(token.credentials)
    user = await user_repo.get_or_create_by_firebase_uid(db, decoded["uid"], decoded["email"])
    return user
```

---

## 15. First commits (concrete, Week 1)

1. Vite+React scaffold already done. Add Monaco editor + Firebase Auth SDK.
2. Backend: wire `firebase-admin` for token verification. Add `/health` + WebSocket echo endpoint.
3. Wire Monaco `onDidChangeModelContent` to the WebSocket. Log events server-side.
4. Postgres schema migration for `sessions`, `events`, `runs`, `transcripts`, `reports`, `users` (firebase_uid PK).
5. Build a "replay" endpoint that reads events from DB and reconstructs final code string — verifies lossless capture.

If these five ship in the first 3 days, the foundation is solid.
