# 🚀 AI Marketing Agent

A **guided marketing specialist** built on LangGraph — not a general chatbot. Six focused
marketing workflows, a hard 8-turn conversational budget, a strict marketing scope guard, and
structured, validated deliverables.

## 1. Project overview

The agent takes a user from a marketing requirement to a finished deliverable:

```
MARKETING REQUIREMENT → UNDERSTAND → PLAN → CREATE → ANALYZE → OPTIMIZE
```

Two API keys power everything: **OpenRouter** (all reasoning) and **Firecrawl** (optional web
retrieval). No Google Analytics, Ads, HubSpot, Semrush or Tavily keys are required.

## 2. Product philosophy

- **Guided workflow, not open-ended chat.** You pick a workflow; it interviews you.
- **Ask only what's needed.** Multiple facts are extracted from one message; answered questions
  are never repeated.
- **Bounded conversation.** Maximum 8 turns per session; it generates the moment it has enough.
- **Marketing only.** Off-topic requests are redirected, never answered.
- **Feature locked.** A session stays inside the workflow you chose.
- **It never executes.** No publishing, sending, launching, spending or CRM writes.

## 3. The six features

| Workflow | What it produces |
|---|---|
| 🎯 Campaign Planner | 16-section campaign plan: objective, audience, problem, positioning, message, theme, funnel, channels, phases, content, timeline, KPIs, dependencies, assumptions, risks, next actions |
| ✍️ Content Generator | Content brief + channel-native pieces (LinkedIn, IG, blog, landing page, ads, headlines, CTAs, video scripts, carousels) with TOFU/MOFU/BOFU awareness and repurposing |
| 🔍 SEO Generator | Keyword intelligence + clusters + intent, pillar/cluster strategy, content briefs, on-page SEO, and optimization findings for a real URL or pasted content |
| ✉️ Email Generator | Single emails or full sequences with subjects, alternates, preview text, bodies, CTAs, personalization, A/B ideas |
| 📊 Marketing Analytics | Executive summary, performance overview, what/why happened, anomalies, opportunities, prioritized actions, experiments, missing-data notes |
| 🕵️ Competitor Analysis | Competitor profiles, positioning/messaging comparison, SEO opportunities, strengths/weaknesses, market gaps, **Opportunity Finder**, actions — with observed vs inferred clearly split |

## 4. Architecture

```
Streamlit UI  →  SessionManager  →  LangGraph  →  Nodes  →  Services (OpenRouter / Firecrawl)
                      │                              │
                      └──────── Session + MarketingContext (structured memory) ─────┘
```

- `app/graph` — state, guards, nodes, routing, compiled graph
- `app/features` — one `FeatureSpec` per workflow (required fields, questions, output model)
- `app/prompts` — 13 small, marketing-specific prompts (no giant runtime mega-prompt)
- `app/models` — Pydantic models for context, session and all six deliverables
- `app/services` — LLM, Firecrawl, rate limiting, CSV parsing, JSON repair, sessions

## 5. LangGraph workflow

```
START
 ├─(regenerate/refine)──────────────→ web_research → generate_output ─┐
 └─(message)→ scope_guard ─┬─ off-topic → redirect → END              │
                           └─ feature_router ─┬─ switch → redirect → END
                                              └─ load_context
                                                   → extract_information
                                                   → validate_required_fields
                                                   → turn_budget_check
                                                        ├─ ask_next_question → END
                                                        ├─ confirmation      → END
                                                        └─ web_research ──────┘
 generate_output → quality_check ─┬─ pass → completed → END
                                  └─ fail + turns left → clarify → END
```

States: `START · COLLECTING_CONTEXT · READY_TO_GENERATE · GENERATING · QUALITY_CHECK ·
COMPLETED · REDIRECT_REQUIRED · ERROR`

## 6. Conversation turn control

A turn = one assistant reply. `turn_count` and `max_turns` live in the session, which lives in
LangGraph state.

- The opening question is turn 1.
- `turn_budget_check` always reserves one turn for the deliverable itself.
- Ready + turns available → confirmation summary; ready + tight budget → generate immediately.
- Budget exhausted → generate the best possible result and list assumptions.
- **Off-topic redirects do not consume turns.** Neither do CSV/URL attachments.

## 7. Marketing scope guard

Three cheap layers before any model call: URL/confirmation detection, ~120 marketing terms,
and off-topic regexes (weather, code, recipes, travel, general knowledge…). Only genuinely
ambiguous messages reach the LLM classifier, and terse answers during an active interview are
treated as on-topic. Off-topic → a feature-specific redirect, no answer, no Firecrawl, and on
the fully-heuristic paths, no LLM call at all.

## 8. Marketing Context

One `MarketingContext` model (business, audience, brand, goals, campaign, content, SEO, email,
performance, competitive) is shared by all six features. Each feature declares only the fields
it requires. Values merge intelligently: lists de-duplicate, aliases map (`product` →
`product_or_service`), and empty/unknown values are discarded. Context carries over when you
switch features.

## 9. OpenRouter setup

1. Get a key at <https://openrouter.ai/keys>
2. `OPENROUTER_API_KEY=sk-or-v1-…`
3. `OPENROUTER_MODEL=openai/gpt-4o-mini` (any OpenRouter model id works)

Used for: scope classification, information extraction, next-question generation, all six
generators, and the quality check. JSON mode is used when supported, with automatic fallback
and a one-shot repair pass if the JSON is malformed.

## 10. Firecrawl setup

1. Get a key at <https://firecrawl.dev>
2. `FIRECRAWL_API_KEY=fc-…`

Called **only** in the `web_research` node, immediately before generation, only for SEO
Generator and Competitor Analysis, only for URLs you supplied, once per URL per session, capped
by `MAX_WEB_PAGES_PER_SESSION`. Failures (429, timeout, invalid/private URL, empty page) never
break the run — the report continues and marks the content as inferred.

## 11. Environment variables

See `.env.example` — `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `OPENROUTER_BASE_URL`,
`OPENROUTER_FALLBACK_MODEL`, `FIRECRAWL_API_KEY`, `FIRECRAWL_BASE_URL`, `MAX_TURNS`,
`MAX_REFINEMENTS`, `MAX_LLM_CALLS_PER_SESSION`, `MAX_WEB_PAGES_PER_SESSION`,
`LLM_CALLS_PER_MINUTE`, `FIRECRAWL_CALLS_PER_MINUTE`, `REQUEST_TIMEOUT`, `MAX_RETRIES`,
`ENABLE_QUALITY_CHECK`, `ENABLE_WEB_RESEARCH`, `MOCK_LLM`, `LOG_LEVEL`.

## 12. Installation

```bash
git clone <your-repo> marketing-agent && cd marketing-agent
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
# edit .env and add OPENROUTER_API_KEY
```

## 13. Run commands

```bash
python -m app.main check                 # verify configuration (never prints full keys)
python -m app.main ui                    # launch Streamlit → http://localhost:8501
streamlit run app/ui/streamlit_app.py    # equivalent
python -m app.main demo campaign_planner # scripted CLI run (works with MOCK_LLM=true)
```

## 14. Test commands

```bash
pytest                       # all tests, no API keys needed
pytest -v
pytest tests/test_turn_limit.py
pytest -k scope
```

## 15. Sample workflows

**Campaign Planner** — "We're launching an AI CRM for early-stage SaaS companies in the US and
want leads on LinkedIn over 30 days." → six fields extracted at once → one question about
budget/offer → confirmation → full plan. Three turns of user input.

**Content Generator** — "LinkedIn post for SaaS founders, TOFU, conversational" → asks the goal
→ generates brief + post + variations.

**SEO Generator** — "Optimize https://example.com/pricing for commercial intent" → URL captured
→ asks audience → Firecrawl reads the page at generation time → full SEO report.

**Email Generator** — "5-email nurture sequence for trial users who haven't converted" →
confirms offer/CTA/tone → complete sequence.

**Marketing Analytics** — upload CSV in the sidebar (no turn used) → say what it covers → report
with CTR/CPL/CAC computed from *your* numbers only.

**Competitor Analysis** — "Compare our AI CRM to HubSpot and Pipedrive" + URLs → pages retrieved
→ report with Opportunity Finder and observed/inferred separation.

## 16. Error handling

Missing keys (clear warning + mock mode), invalid model names (fallback model or a plain
message), 401/403 (never echoes the key), 429 (exponential backoff, honors `Retry-After`),
timeouts and network errors (retry then friendly message), malformed JSON (repair pass, then
prose fallback), invalid/private URLs (blocked by an SSRF guard), empty pages, ragged CSVs
(reported, never imputed), and any unexpected graph exception (session preserved, error state).

## 17. Limitations

- In-memory sessions only; a Streamlit restart clears them.
- Keyword volumes, difficulty and benchmark verdicts are qualitative — validate in a real tool.
- Firecrawl reads one page per URL; it does not crawl entire sites.
- Analytics has no live platform integrations in v1; you supply the data.
- Output quality depends on the OpenRouter model you choose.
- `MOCK_LLM=true` produces placeholder text, useful only for verifying the workflow.

## 18. Future extensions

Optional adapters (never required) for Google Analytics, Google/Meta/LinkedIn Ads, HubSpot,
Mailchimp, CRMs and SEO platforms would slot in as new `services/` clients plus optional
context fields — the graph, scope guard and turn budget stay unchanged. Also natural: persistent
storage via a LangGraph checkpointer, multi-user auth, and a FastAPI layer beside the UI.

---
**Non-goals:** this system never publishes content, sends email, launches ads, spends budget,
modifies CRM data or posts to social media. It plans, generates, analyzes, recommends and
optimizes.
