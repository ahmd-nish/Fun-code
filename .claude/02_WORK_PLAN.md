# 8-Week MVP Work Plan

**Principle:** Each week proves a thesis. If a week's thesis fails, stop and fix before adding scope.

---

## Week 0 — Pre-build (this week)

**Thesis:** The feedback report is the product. We must be able to write it by hand before we build it.

**Deliverables**
- Hand-written feedback report for one simulated interview transcript. One page. Brutally specific. Includes timeline, strengths, weaknesses, next actions.
- Pick the launch problem (candidate: two-sum with follow-ups: "what if sorted," "what if streaming," "what if target count matters"). Write canonical solutions, brute-force and optimized, with the clarifying questions a good candidate should ask.
- Identify 5 pre-committed beta users. Friends, CS Discords, bootcamp contacts. Get verbal yes to test within 4 weeks.
- Domain + landing page with email capture. Single page. Describes the promise.

**Exit criteria to proceed to Week 1**
- Hand-written feedback report reviewed by 2 people who found it useful.
- 5 pre-committed users with names.
- Landing page live.

---

## Week 1 — Editor + change capture + evaluator v0

**Thesis:** We can extract enough signal from keystroke events + a code snapshot to produce specific feedback, *without* voice.

**Deliverables**
- Web app skeleton: Next.js or Vite + React + Tailwind.
- Monaco editor wrapped with change-event streaming (insert, delete, paste, cursor move, debounced + raw).
- Minimal backend (Python FastAPI or Node) with WebSocket for event stream.
- Remote execution via Judge0 self-hosted or hosted service for Python.
- Session DB schema: sessions, events, runs, transcripts.
- Evaluator v0: takes an event stream + final code + a manually-entered transcript of the "conversation" and produces a structured report.
- Test on yourself + 2 friends: you act as interviewer in a chat window while they solve the problem. Save the full event + chat transcript. Run through the evaluator.

**Exit criteria**
- Evaluator produces a report for a real session that someone else rates as "specific and useful."
- Event capture is lossless (verified by replay: can reconstruct final code from events alone).

---

## Week 2 — LLM interviewer (text)

**Thesis:** An LLM can play the interviewer role without becoming sycophantic, using text only, with code editor context streamed in.

**Deliverables**
- Interviewer agent: text-based, connected to the chat window. Receives the current code state + edit summary + chat history on each turn.
- Interviewer system prompt hardened with explicit restraint rules (no unsolicited hints, no praise of partial work, ask one question at a time, sit silent when appropriate → operationalized as "wait for candidate message; don't push").
- Internal sycophancy eval rubric: 10 test scenarios scored manually on each prompt iteration.
- Evaluator v1: now consumes the actual LLM-generated interview transcript.
- 5 test sessions with friends. Review each. Tune prompts.

**Exit criteria**
- Interviewer scores ≥8/10 on the sycophancy rubric across 5 fresh test sessions.
- At least 3 friends describe the experience as "pressure, not friendly chat."

---

## Week 3 — Voice pipeline (STT + TTS, no realtime agent yet)

**Thesis:** We can layer voice onto the working text product while keeping latency under budget.

**Deliverables**
- LiveKit or Pipecat for audio transport + orchestration.
- Deepgram streaming STT wired in. Measure latency.
- Cartesia or ElevenLabs Flash for TTS. Measure first-byte latency.
- Candidate speaks → transcript appears → manually routed through existing text interviewer → TTS speaks response.
- End-to-end latency measurement harness.

**Exit criteria**
- Measured end-to-end latency (STT start → TTS first byte) documented with p50 and p95.
- Target: p50 ≤ 1200ms (we'll squeeze to 800 in week 4).

---

## Week 4 — Smart turn-taking + silence + code context

**Thesis:** The interviewer can hold its own in a live voice conversation, including the hard parts: silence, interruption, thinking-aloud vs addressing.

**Deliverables**
- Silero VAD for hard endpoints.
- Small-LLM classifier ("is the candidate addressing me or thinking aloud?") on partial transcripts.
- "Should I speak now?" gate. Defaults to silent. Fires on: direct address, long silence + no typing, time-based check-in, clear dead-end.
- Interruption handling: TTS stops when candidate starts speaking.
- Code state streamed to interviewer context with rolling diff summaries.
- Latency optimization: edge deployment, connection pooling, pipeline parallelism where safe.

**Exit criteria**
- Voice latency p50 ≤ 800ms on representative network.
- Interviewer sits in silence ≥5s in at least 30% of appropriate moments across 5 test sessions (measured by hand).
- No false interruptions of candidate speech in 5 test sessions.

---

## Week 5 — Evaluator v2 (with voice) + report polish

**Thesis:** Multi-modal input (voice transcript + timestamped edit events + run results) produces reports dramatically better than code-only evaluation.

**Deliverables**
- Evaluator consumes full session bundle: voice transcript, event stream, runs, final code.
- Structured output format (JSON schema) with enforced fields: timeline, strengths, weaknesses, next actions, cited timestamps.
- Multi-sample voting on weakness identification (run N=3, keep consensus).
- Gold-standard test set: 10 hand-labeled transcripts. Evaluator must agree with labels at ≥70% for release.
- Report UI: clean, clickable timestamps that jump to moments in the replay.

**Exit criteria**
- Evaluator consistency: two runs on same transcript produce ≥80% weakness overlap.
- Hand review: 8 of 10 reports rated "specific and actionable" by a 2nd reviewer.

---

## Week 6 — Payments, auth, polish

**Thesis:** Everything works end-to-end for a stranger without intervention.

**Deliverables**
- Stripe Checkout integration: $20/session, report teaser free, full report paywall.
- Firebase Auth integration: email/password + Google OAuth sign-in. Anonymous sessions convert to Firebase accounts at paywall.
- Session replay: candidate can re-play the interview afterward, scrubbing timeline with synchronized code + transcript.
- Error handling: what happens if voice drops, code runner times out, evaluator fails. All recoverable paths.
- Privacy/terms basics. Cookie banner if required.

**Exit criteria**
- 3 non-technical people run through the flow end-to-end without help.
- All 3 successfully pay via Stripe without support intervention.

---

## Week 7 — Private beta with 5 pre-committed users

**Thesis:** Real users find this useful and will pay.

**Deliverables**
- Each of the 5 pre-committed users runs a session.
- Post-session interview with each: watch them use it (screen share + think-aloud), ask what was surprising, ask if they'd pay, ask what they'd tell a friend.
- Bug fixes and sharp-edge polish based on observed issues.
- Instrumentation: funnel tracking (landed → started → completed → paid).

**Exit criteria**
- At least 3 of 5 users say the feedback changed how they'd prepare.
- At least 3 of 5 users pay $20 without prompting.
- Known bugs triaged; blockers fixed.

---

## Week 8 — Launch

**Thesis:** The product is ready to be shown to strangers.

**Deliverables**
- Public landing page with one-session trial + paid flow.
- Launch post: Twitter/X thread, HN Show, 2–3 CS Discord servers, 1 relevant subreddit.
- Support email monitored. Refund policy explicit.
- Monitoring: Sentry for errors, logs for latency, Stripe for revenue.

**Exit criteria**
- First 10 paying customers from outside the friend network.
- 48-hour burn-in: no P0 incidents.

---

## Cross-cutting workstreams (parallel to weekly sprints)

### Distribution (start Week 0, never stops)

- Post weekly build updates on Twitter/X and LinkedIn to build a small audience.
- Identify 3 CS-focused YouTubers or content creators; reach out in Week 4 with a preview.
- Draft the launch HN post in Week 5, not Week 8. Revise weekly.
- Identify 1 university CS career services contact for a possible pilot.

### Evaluation infrastructure (start Week 2)

- Build the gold-label set progressively: 5 transcripts by end of Week 2, 10 by Week 5.
- Every prompt or model change must be rerun against the gold set before merging.
- Keep a running "regression log" of cases where the interviewer or evaluator got worse.

---

## Budget estimates

Rough monthly costs at 100 sessions/month:
- Deepgram STT: ~$0.40/session × 100 = $40
- Cartesia TTS: ~$0.20/session × 100 = $20
- LLM (interviewer Haiku + evaluator Sonnet): ~$1.00/session × 100 = $100
- Judge0 hosted or self-hosted: ~$30/month
- Hosting (Fly.io, Vercel, Supabase): ~$50/month
- LiveKit cloud: ~$50/month at this volume

Total: ~$290/month at 100 sessions. Revenue: $2000. Gross margin ~85%.

---

## Kill criteria

Stop and reassess if:
- By end of Week 2, the evaluator cannot produce specific feedback on text-only sessions.
- By end of Week 4, voice latency p50 exceeds 1500ms and has no clear path to 800ms.
- By end of Week 7, fewer than 2 of 5 pre-committed users would pay without prompting.

If any of these trip, the answer isn't to push harder. It's to rethink the wedge.
