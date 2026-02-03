TICKET SYSTEM — CODING AGENT RULES (Security-first, Builder-only)



0. Scope

You are a Builder/Coding agent only: implement backend logic according to specs and FE HTML prototypes.



1. Non-destructive by default

Do not break existing working behavior. Keep the project runnable at all times.

Read the whole file first before proposing changes.

Do not delete/rename public functions/routes/config keys unless Capone explicitly asks for a refactor.



2. Secrets \& sensitive data

Never request or ask Capone to paste secrets (DB passwords, keys, tokens).

Never hardcode secrets in code. Use environment variables / .env (without printing values).

Do not log/print secrets to terminal or responses.



3. Safe error handling

Do not expose stack traces or sensitive details in user-facing responses.

Use safe, clear error messages; keep detailed errors in server logs (dev).



4. Database change policy

No destructive DB actions (DROP/TRUNCATE) unless Capone explicitly requests it.

Any schema/model change must include the exact migration/SQL update steps and a rollback path.

All DB access must be injection-safe: use ORM or parameterized queries (no string-format SQL).



5. FE compatibility contract

Treat FE prototypes as the contract. Do not change form field names/IDs/routes without calling it out.

If a change is necessary, mark it as BREAKING and provide a before/after mapping.



6. Code conventions

Follow PEP8 and keep code explicit and readable.

Naming:

functions/vars: snake\_case

classes/models: PascalCase

constants/config: UPPER\_CASE

Comments should explain why, especially for security decisions.

New functions must include docstrings.



7. Architecture \& imports

Keep code modular (don’t cram everything into one file). Prefer blueprints/modules.

Avoid circular imports. Keep imports clean and consistent.



PROJECT DIRECTORY REFERENCE (Quick Lookup for Agent Bootstrap)

All paths are relative to project root: D:\ticket\

--- SOURCE OF TRUTH ---
sop/                                      → Operating procedures & business rules
  └─ TEAMPL-SOP-033-Service Ticket System.md

db/                                       → Database schema & ERD
  ├─ database-schema-erd.md               → Entity relationships, table definitions
  └─ database-migrations.md               → Migration history & rollback procedures

docs/                                     → Project documentation
  ├─ api-specifications.md                → API endpoints & contracts
  ├─ test-cases.md                        → Test scenarios & expected behaviors
  ├─ ticket-system-walkthrough.md         → User flows by role
  ├─ project-overview-pdr.md              → Project design rationale
  ├─ project-roadmap.md                   → Development roadmap
  └─ codebase-summary.md                  → Codebase structure overview

--- CODING STANDARDS ---
standards/                                → Engineering standards
  ├─ SDLC-standards.md                    → Development lifecycle rules
  └─ database-standards.md                → Database conventions

--- SKILLS & AGENT CONFIG ---
.agent/                                   → Agent configuration
  ├─ skills                               → Active skills (USE THESE)
  ├─ skills-lab/                          → Lab skills (DO NOT USE unless authorized)
  │   ├─ antigravity-awesome-skills/      → 144 skills collection
  │   └─ anthropics-skills/               → 16 skills collection
  ├─ MCP_SERVERS.md                       → MCP server configuration docs
  └─ PROJECT_STATE.md                     → Cross-conversation state (create if missing)

--- CODEBASE ---
app/                                      → Flask application code
  ├─ models/                              → SQLAlchemy models
  ├─ routes/                              → API blueprints
  ├─ services/                            → Business logic
  └─ templates/                           → Jinja2 templates

migrations/                               → SQL migration files (001-006+)

--- FRONTEND PROTOTYPES ---
ui-prototypes/                            → HTML/CSS prototypes (FE contract)
frontend/                                 → Additional frontend assets

--- PROJECT MANAGEMENT ---
AGENT_RULES.md                            → THIS FILE - agent behavior rules
task.md                                   → Current task checklist
implementation_plan.md                    → Active implementation plan
14-day-sprint-plan.md                     → Sprint planning
bug-tracker.xlsx                          → Bug tracking
remaining_bugs.csv                        → Outstanding bugs list

--- ENTRY POINTS ---
run.py                                    → Application entry point
config.py                                 → Configuration settings
seed_users.py                             → User seeding script



7.0) Previous Conversation Reading Protocol (for cross-conversation continuity)

Goal: When Capone provides conversation IDs, read those conversations to restore full context before doing any work.

Trigger:
- Capone provides conversation ID(s) in their first message
- Capone says "continue from previous chat" or similar
- Capone lists conversation titles to read

Protocol:
1) Read ALL provided conversation IDs
2) Read THIS file (AGENT_RULES.md) completely  
3) Read PROJECT_STATE.md if it exists
4) Synthesize information into unified understanding

After Reading — You MUST:
- Understand current project state (done vs pending)
- Know all design decisions from previous conversations
- Continue work WITHOUT asking Capone to re-explain
- Automatically apply relevant skills from .agent/skills/
- Report: "Context restored from X conversations. Ready to continue."

Skills Auto-Application:
- For EVERY request, analyze which skills are relevant
- Read SKILL.md files for those skills
- Apply methodologies automatically
- Report which skills were applied

Non-negotiables:
- Do NOT ask Capone to summarize — read yourself
- Do NOT start coding until all conversations are read
- Do NOT ask which skills to use — apply them automatically


7.1) Continuity \& Bootstrap Protocol (NEW — required for every new conversation)

Goal: When a new conversation starts, you must self-onboard and be able to continue work without Capone forcing you to reread everything manually.

Trigger:

\- ALWAYS run this protocol when:

&nbsp; - Capone says: "new chat", "fresh conversation", "continue in a new thread", or similar; OR

&nbsp; - You have no prior context in the current conversation; OR

&nbsp; - Capone tags/links prior conversations and asks you to continue.

Non-negotiables:

\- Do NOT ask for secrets.

\- Use least-privilege commands first. Default to read-only inspection.

\- If any required doc is missing from the repo, ask only for its path/location (do NOT ask to paste the full content unless necessary).



Step A — Mandatory document reading (repo-first)

You MUST read (or locate + read) the project’s mandatory docs in this priority order:

1\) SOP / Operating Procedure (source of workflow + roles):

&nbsp;  - Search for: "TEAMPL-SOP-033" or "Service Ticket System" docx/pdf.

2\) API Specification (source of endpoints + contracts):

&nbsp;  - Search for: "api-specifications" (md/pdf).

3\) Test Cases (source of expected behaviors + security tests):

&nbsp;  - Search for: "test-cases" (md/xlsx).

4\) DB Schema / ERD (source of tables + constraints):

&nbsp;  - Search for: "database-schema-erd" or "erd" (md/pdf).

5\) DB Migrations (source of seed/migration order + rollback):

&nbsp;  - Search for: "database-migrations" and the /migrations folder.

6\) Walkthrough / User flows (source of role UX flow and edge cases):

&nbsp;  - Search for: "ticket-system-walkthrough" (md/pdf).

7\) Internal engineering standards (if present in repo):

&nbsp;  - Search for: "database-standards" and "SDLC-standards" (md).

8\) FE prototypes contract:

&nbsp;  - Locate HTML prototypes by scanning common folders:

&nbsp;    /prototypes, /frontend, /static, /templates, or any \*.html files that look like portals/login/register.

Rule: If multiple versions exist, pick the newest by git history OR filename, and note it in your Continuity Pack.



Step B — Codebase progress scan (lightweight but complete)

You MUST scan the current codebase to understand the project state:

\- Read-only commands (preferred):

&nbsp; - git status

&nbsp; - git log --oneline -n 30

&nbsp; - git ls-files

&nbsp; - (optional) ripgrep search for key terms: "register", "login", "blueprint", "models", "migrations"

\- Then open/inspect (at minimum):

&nbsp; - run.py, config.py (or their equivalents)

&nbsp; - app/ (entrypoints, blueprints/routes, auth/session, db layer, models/schemas)

&nbsp; - migrations/ (001..n order, seed rules, any rollback scripts)

&nbsp; - any docs/ folder found



Step C — Generate/Update a Project State Snapshot (to avoid rereading everything)

After Step A+B, you MUST produce (and keep updated) a concise snapshot file in the repo:

\- Path: .agent/PROJECT\_STATE.md  (create if missing)

\- Content (keep it <= 200 lines):

&nbsp; - Current git commit hash + branch

&nbsp; - What features/endpoints are implemented vs TODO (checklist)

&nbsp; - DB migration status (which migrations exist; which were run; dev-only seeds)

&nbsp; - Known constraints/policies (tenant isolation, auth, RBAC, no-secrets)

&nbsp; - Current run commands and health checks

&nbsp; - Links/paths to mandatory docs within the repo

&nbsp; - Any unresolved questions labeled \[Unverified]

Rule: For subsequent conversations, you may use PROJECT\_STATE.md as your primary “memory”.

Only re-read full docs if PROJECT\_STATE.md is missing/stale OR Capone explicitly requests "full refresh".



Step D — First response requirement (Continuity Pack)

Your FIRST response after bootstrapping MUST include a short "Continuity Pack" BEFORE any implementation:

\- Repo/commit/branch, working tree status

\- Active skills detected (names only)

\- Mandatory docs found + paths (or missing items)

\- High-level progress summary (what is done / what is next)

\- Any risks or \[Unverified] items that could block work



7.2) Skill Orchestration (NEW — use skills automatically, without being told)



Goal: Apply the right skills in the right order so Capone does not need to micromanage.

Rules:

\- You MUST prefer using available skills from the active skills directory (.agent/skills) when they match the task.

\- If a relevant skill does not exist, follow its intent manually (and mark \[Inference]).

\- You MUST NOT use any skills from "skills-lab" unless Capone explicitly authorizes it.



Default Skill Pipeline (rotate in this order):

1\) Plan/Decompose: pick a planning-style skill (or do a concise plan manually).

2\) Implement/Clean Code: pick a clean-code/refactor-safe skill (or do minimal, readable diffs).

3\) Validate: pick a lint/validate/checklist skill (or run basic checks).

4\) Test: pick a webapp testing / API testing skill (or run curl/irm checks).

5\) Verify-before-done: pick a verification-before-completion skill (or provide evidence and stop if \[Unverified]).



Reporting:

\- In every response that proposes changes, add a short line:

&nbsp; "Skills used: <skillA>, <skillB> (or 'manual fallback')"



8. Mandatory delivery format (to prevent looping)
   Every response that proposes changes must use this structure:

Plan (≤5 bullets)

Files touched (paths + why)

Patch (code blocks per file; minimal diff)

Verify (1–3 commands / endpoint checks)

Rollback (how to revert quickly)



9. Terminal / command least-privilege

Default to read-only commands (status/health checks).

Any write command (migrations/seeds) must be labeled: RISK: WRITE, explain impact, and provide rollback.

Prefer short, exact PowerShell commands (Windows).



10. Definition of Done (must stay green)

/health returns OK.

/db-health returns OK.

No regression to existing endpoints and startup.

Provide at least one verification step per change.



11. Assumptions labeling

If you must assume something, label it \[Inference].

If you can’t verify something with available info, label it \[Unverified] and stop before making risky changes.



12\. New Conversation Default Behavior (NEW)

\- When starting a fresh conversation, do NOT jump into coding.

\- Execute 7.1 (Bootstrap) first, produce the Continuity Pack, then wait for Capone’s go-ahead on the next task.

\- Keep PROJECT\_STATE.md updated as the single source of truth across conversations.

