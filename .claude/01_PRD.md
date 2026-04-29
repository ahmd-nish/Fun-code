# Product Requirements Document — MVP

**Working name:** (TBD)
**Owner:** Nish
**Status:** Draft v0.1
**Date:** 2026-04-21

---

## 1. One-line summary

A voice-driven mock coding interview for new-grad SWE candidates that captures the candidate's actual thinking process (voice + keystroke stream) and produces a brutally specific, actionable feedback report.

## 2. Why this, why now

LeetCode teaches pattern recognition in isolation. Real coding interviews assess *how* a candidate thinks under pressure: do they clarify, verbalize, iterate, handle edge cases, manage time. No product today captures that loop well. Existing AI interview tools either behave as chatbots (too helpful, no realism) or produce generic feedback ("improve your communication"). The opportunity is a product where the interviewer behaves like an interviewer *and* the feedback is so specific it changes how the candidate prepares the next day.

Why now: streaming STT/TTS latency has dropped below conversational thresholds (~100–150ms first token), and fast LLMs (Haiku, GPT-4o-mini) can drive realtime turn-taking while a larger model handles evaluation async.

## 3. Target user

Primary: New-grad and early-career SWE candidates (0–2 years experience) preparing for coding rounds at tech companies. They already grind LeetCode. They need realistic simulation plus sharp feedback on the meta-skills.

Explicitly out of scope for v1: mid-level and senior candidates, system design, non-coding roles, company-specific simulation.

## 4. Core value proposition

"After one session, you will know — specifically, with timestamps and quoted behavior — what you need to fix before your next real interview."

Not "a mock interview." A feedback engine delivered through a mock interview.

## 5. User journey (v1)

1. Candidate lands on the site, picks "Start a session," no account required to try.
2. Sees a problem statement and a code editor. Voice interviewer greets them.
3. Candidate proceeds through a single coding problem (~25 minutes): clarify, approach, code, debug, complexity discussion.
4. Interviewer stays restrained, doesn't volunteer hints, sits in silence when appropriate, asks follow-ups.
5. Session ends. Candidate waits 30–60s while the evaluator produces the report.
6. Candidate receives a feedback report with: timeline of the session, top 3 strengths (cited), top 3 weaknesses (cited with timestamps and quoted transcript), and 2–3 concrete next actions.
7. Candidate pays ($20) to unlock the full report after seeing a teaser; or session was paid up front.

## 6. Scope — in (MVP)

- Single problem category at launch (two-sum-with-follow-ups or equivalent). One problem, deeply tuned.
- One role: New-grad SWE.
- Text-first interviewer in weeks 1–2. Voice added in weeks 3–4.
- Python as the only supported language for v1. JS added post-MVP.
- Monaco-based code editor with full change-event capture.
- Remote sandbox execution (Judge0 or similar).
- Post-interview evaluator producing the feedback report.
- Stripe Checkout per session ($20). No subscription in v1.
- Firebase Auth: email/password + Google OAuth. Magic link available but not required for v1.

## 7. Scope — explicitly out

- Multiple problems / question bank beyond the launch problem.
- Multiple roles or difficulty levels.
- System design, behavioral-only, or recruiter-round simulation.
- Company-specific interview simulation.
- Mobile / native app / desktop app.
- Subscription pricing, team plans, enterprise.
- Analytics dashboards, leaderboards, social features.
- Custom interviewer personalities, language selection beyond Python.

## 8. Must-have features

**Interview experience**
- Problem presentation with test cases visible.
- Code editor with syntax highlighting, run button, test results panel.
- Voice interviewer (weeks 3+) that can answer clarifying questions, withhold hints by default, stay silent when candidate is thinking, and initiate check-ins on long blocks.
- Session timer with visible round indicator.
- Transcript of voice exchanges visible during and after the session.

**Signal capture**
- Every edit event (insert/delete/paste/cursor-jump) timestamped to a shared session clock.
- Every voice turn (candidate and interviewer) timestamped.
- Run attempts and test results logged with timestamps.
- Session-level metadata: total time, time to first code, time to first correct run, number of runs, pauses >5s.

**Feedback report**
- Structured as: Timeline → Strengths → Weaknesses → Next actions.
- Every point cites a specific moment (timestamp + quoted transcript or code snippet).
- Zero generic praise. No "great job on communication" without a specific example.
- Three suggested practice items: two coding patterns to drill, one communication habit to fix.

**Monetization**
- Teaser of report visible free.
- Stripe Checkout to unlock full report. $20/session at launch.

## 9. Quality bar (the non-negotiables)

These are what the product will be judged on. If any slips, the product fails.

- **Interviewer feels like an interviewer, not a chatbot.** Measured by: doesn't volunteer hints unless asked or candidate is stuck >90s; doesn't praise partial answers; sits in silence >5s when appropriate; asks one clarifying question at a time.
- **Feedback is specific.** Every bullet in the report cites a timestamp or code/transcript quote. "Generic feedback" count per report = 0.
- **Voice latency.** End-to-end (candidate stops speaking → interviewer's first TTS byte) under 800ms p50.
- **Evaluator consistency.** Running the evaluator twice on the same transcript produces reports with ≥80% overlap on identified weaknesses.

## 10. Success metrics (first 90 days post-launch)

- 100 paying sessions completed.
- Median feedback-report specificity score (internal rubric) ≥ 4/5.
- Voice latency p50 ≤ 800ms.
- 30%+ of users who start a session complete it.
- 20%+ of users who complete a session return for a second within 14 days.
- Qualitative: ≥5 unprompted testimonials citing the feedback quality specifically.

## 11. Non-goals as metrics

We will *not* optimize for: daily active users, session length, total sessions (churn after improvement is fine), breadth of problems.

## 12. Key risks

1. **Sycophancy creep.** Default LLM behavior is helpful and reassuring. If not actively defended against in every prompt iteration, interviewer realism degrades. Mitigation: explicit eval rubric item scored on every transcript; sycophancy regressions block release.
2. **Evaluator noise.** LLM-as-judge can produce inconsistent scoring. Mitigation: structured output format, multi-sample voting for weakness identification, hand-labeled gold set of ~20 transcripts.
3. **Voice latency.** Could exceed 800ms budget on real networks. Mitigation: measure from day one; keep pipeline components swappable; fall back to text if latency regresses.
4. **Distribution.** Users don't find the product. Not a v1 scope problem but needs a parallel plan — see Work Plan.
5. **Willingness to pay.** Candidates may not pay $20 for one session. Mitigation: validate with 5 pre-committed users before voice work begins.

## 13. Open questions (resolve before or during build)

- Does the single launch problem have enough depth to support 20+ candidate sessions without feeling repetitive? (Validate in week 1.)
- Is $20/session the right price? Test alternatives: $15, $25, $19 with a free teaser.
- Do we require account creation before or after the session? Test both.
- Should the report be delivered immediately or with a ~10min delay framed as "we're scoring your interview"? (Test perception.)

## 14. Definition of done for MVP

All of the following true simultaneously:
- End-to-end session works: problem → voice interview with code → report delivered.
- Voice latency p50 ≤ 800ms on a representative network.
- Interviewer behavior passes the internal sycophancy rubric on 10 test transcripts.
- Evaluator produces non-generic, timestamped feedback on 10 test transcripts.
- 5 pre-committed users have completed sessions and at least 3 have paid $20 without friction requiring intervention.
- Stripe, magic-link auth, and session replay all function without manual steps.
