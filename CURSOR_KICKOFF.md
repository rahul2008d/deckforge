# How to run these fixes with Cursor

## Step 1 — Drop both files in your project root

```bash
# From your deckforge project root (where pyproject.toml lives)
cp ~/Downloads/CONTEXT.md ./CONTEXT.md
cp ~/Downloads/CURSOR_TASKS.md ./CURSOR_TASKS.md
```

## Step 2 — Open Cursor's chat (Cmd+L on Mac)

Make sure you're in **Agent mode**, not Ask mode. Look at the bottom-left of the chat panel — it should say "Agent" or have a robot icon. If it says "Ask", click it and switch to Agent.

## Step 3 — Paste this exact kickoff prompt

```
I'm working on a Python SaaS called Deckforge. Before doing anything, read these
files to understand the codebase:

1. CONTEXT.md (read this FIRST — it explains the architecture and conventions)
2. CURSOR_TASKS.md (the task list you'll execute)
3. pyproject.toml (dependencies and project metadata)
4. src/deckforge/slide_ir.py (the typed slide schema)
5. src/deckforge/theme.py (brand → design tokens)
6. src/deckforge/rendering/renderer.py (template registry)
7. src/deckforge/rendering/templates_v2.py (3 main templates)
8. src/deckforge/rendering/templates_v2_rest.py (other 8 templates)
9. src/deckforge/ai.py (the deterministic outline parser)
10. src/deckforge/app.py (FastAPI routes)
11. src/deckforge/web/templates/new_deck.html (the form)
12. src/deckforge/web/static/style.css (the CSS)

After reading those files, give me a one-paragraph summary confirming:
- You understand the SlideIR contract is the boundary between AI and rendering
- You know where to find templates (rendering/templates_v2*.py)
- You know how to run the smoke test (uv run python tests/smoke_render.py)
- You know to use relative paths, not absolute /home/claude/... paths

DO NOT make any code changes yet. Just read and summarize.
```

Cursor will read everything and reply with a summary. Read the summary. If it says
something wrong (e.g. "I'll add Tailwind for the form" — no), correct it before
proceeding.

## Step 4 — Run tasks one at a time (recommended)

Once Cursor has the context, paste this for each task:

```
Execute Task 1 from CURSOR_TASKS.md. Show me the diff before applying.
After applying, run the verification command listed in the task's "Acceptance criteria"
and confirm each criterion passes.
```

Replace `Task 1` with `Task 2`, `Task 3`, etc. as you go. Review each diff. If a
diff looks wrong, tell Cursor what's off and ask it to revise.

## Step 5 — Or batch run all tasks (faster, riskier)

If you trust the agent and want to YOLO it:

```
Execute every task in CURSOR_TASKS.md sequentially. For each task:
1. Read the task description
2. Make the changes
3. Run the verification commands in "Acceptance criteria"
4. If any criterion fails, STOP and explain what went wrong
5. Otherwise proceed to the next task

Run the smoke test (uv run python tests/smoke_render.py) after every task and
verify it doesn't crash. Stop immediately if the smoke test fails at any point.

When all 7 tasks are done, run the smoke test one final time and tell me to open
storage/smoke/from_outline.pptx to verify.
```

This will take ~10 minutes if it goes smoothly. Watch the chat — Cursor will
narrate each task and show diffs. You can hit "Reject" on any individual edit
and it'll skip and continue.

## Step 6 — Verify the final result

After Cursor finishes, run these yourself to double-check:

```bash
uv run python tests/smoke_render.py
open storage/smoke/all_archetypes.pptx
open storage/smoke/from_outline.pptx
```

Then start the server and try the full web flow:

```bash
uv run deckforge
```

Visit http://localhost:8000, sign in, click "New deck". You should see:
- An 8-swatch palette grid (no more text inputs for color, by default)
- An "Use custom hex colors" expandable section below it
- A "Headline" field above the brief textarea
- No font dropdown (it's been replaced with a hidden input locked to Inter)

Generate a deck using the test outline at the bottom of CURSOR_TASKS.md.
Compare the output to the Q4_Strategic_review.pptx you sent me earlier.

## Common issues with Cursor

**It doesn't read all the files.** Cursor sometimes skips reading files it
considers "unrelated." If it makes a change that breaks something, the most
common cause is it edited a file without reading the file that imports it.
Force it to re-read with: "Re-read src/deckforge/app.py before continuing."

**It uses old patterns.** Cursor's training data may suggest `Union[X, Y]` or
`from typing import Optional`. The codebase uses Python 3.13 syntax (`X | Y`,
`X | None`). If you see old syntax in a diff, tell Cursor: "Use Python 3.13
type syntax — `X | Y` not `Union[X, Y]`, and `X | None` not `Optional[X]`."

**It tries to add dependencies.** If Cursor wants to `uv add some-package`,
push back unless you understand why. The codebase is intentionally lean.

**It hardcodes paths.** Watch for `/Users/...` or `/home/...` showing up in
diffs. Always use `Path(__file__).parent / ...` for project-relative paths.

**It generates pretty-but-broken Python.** Always ask to see the diff first,
and run the smoke test after every task. The smoke test is the truth.

## When to override Cursor's suggestions

If Cursor proposes:
- Adding a JS framework → No, reject.
- Adding Tailwind or a CSS framework → No, reject.
- "Refactoring while we're here" → No, single-purpose tasks only.
- Changing the SlideIR schema in a way the templates don't expect → No, that's
  a separate task that touches both producers and consumers.
- Adding tests beyond what's in the tasks → Optional, but ideally save for a
  separate "add tests" task.

## What you should personally verify (don't trust the agent for these)

- The output .pptx files actually look better than before. Open them yourself.
- The web form at `/app/new` looks like the new design. Look at it yourself.
- A deck generated through the web flow uses the new palette and has Inter
  font and includes the headline. Test it yourself.

The agent will tell you "all acceptance criteria passed" and that may be true
in a narrow technical sense while the visual quality is wrong. Trust your eyes
over the agent's report.
