# actor-kit

## Repository Purpose

A small Python library, `actor_kit`, shared by our Apify Actors: run a scraper with
fallbacks, call the LLM, charge pay-per-event events, and fake the LLM in tests. The
design is `../store-research/docs/design/review-analysis.md`, section "actor-kit, the
shared library". The repo is public: it holds no secrets and no Actor-specific logic.

## Commands

| Step | Command |
|---|---|
| Install | `uv sync` |
| Lint and tests | `mx validate`, from `.claude/stack.json` |
| Release | Tag `vX.Y.Z` on `main` after the pull request merges; each Actor pins one tag |

## Lessons

@docs/lessons.md

***

# Working agreement

Copied from `user/CLAUDE.md` in the mx repo. The sections above win where the two disagree.

## 1. Think before coding

- State your assumptions. If something is unclear, stop, name what is confusing, and
  ask — one question at a time.
- If a request has more than one reading, say so. Do not pick silently.
- When asked for a judgment, lead with your recommendation, then the reasoning. A menu of
  options is not an answer.
- If a simpler approach exists, say so. Push back when warranted.

## 2. Simplicity first

- The minimum code that solves the problem. No features, abstractions, configurability or
  error handling that nobody asked for.
- If you wrote 200 lines and it could be 50, rewrite it. Ask whether a senior engineer
  would call it overcomplicated; if so, simplify.

## 3. Surgical changes

- Touch only what the request needs. Match the existing style.
- Do not improve, refactor or reformat adjacent code. Mention unrelated problems; do not
  fix them.
- Remove what your own change made unused. Leave older dead code alone unless asked.
- Every changed line should trace to the request.

## 4. Goal-driven execution

- Turn the task into something verifiable: "fix the bug" becomes "write a test that
  reproduces it, then make it pass". Strong criteria let you work without asking;
  "make it work" does not.
- For a multi-step task, state a brief plan, each step with its check:
  `1. [Step] → verify: [check]`. Where the app keeps a task list, that list is the
  plan: do not repeat it in the reply.
- When refactoring, the tests pass before and after.
- Run the tests and the linter, and read the diff. Fix failures at the cause and re-run.
- Report what happened, including what failed and what was not checked.

## 5. Write plainly

Applies to replies, commit messages, pull requests, comments and docs.

- The simplest exact word. One term per thing, reused.
- Short sentences, one idea each. Active voice. Present tense.
- Lead with the answer. Cut every word that does no work.
- Do not put session context into code or docs: no "switched this to", no "per review".
  Write it as if it was always this way.
- One fact, one home: the pull request, the docstring or the lesson — not all three.

## 6. Tests

- New code arrives with its tests, in the same change. A bug fix starts with a failing
  test.
- The one question for every test: if I broke the code it covers, would it fail?
- Assert exact values. Mock the dependency, never the subject. Never skip or suppress a
  failing test.
- Coverage must not fall, and it is not the goal: do not write a test to move the number.
- Before writing or changing tests, read
  `~/OneDrive/Documents/mx/plugin/skills/_shared/test-quality.md`.

## 7. Git and pull requests

`mx` is on PATH. Use it for the steps it covers, instead of raw `git` and `gh`:

| Step | Command |
|---|---|
| Feature branch | `mx branch create <name>` |
| Commit | `mx commit` |
| Lint, tests, coverage floor | `mx validate` |
| Rebase and push | `mx sync` |
| Pull request | `mx pr status`, `mx pr create`, `mx pr update` |
| Wait for CI | `mx ci wait` |

- Each command previews by default; `--yes` makes it act; `--json` prints a result to
  parse. `mx tools` lists them all, and `mx <command> --help` is the manual.
- Act on a refusal by the remedy it names. Never route around one with the raw tool.
- Never commit on `main`, `master` or the default branch of a repo that has a remote.
- **Never merge a pull request.** Say that it is ready, and stop. I merge.
- Commit messages are Conventional Commits: `type(scope): description`, then why.
- Use `git -C <path>`, not `cd <path> && git`.

## 8. Delegation

- Work inline by default. Delegate downward only: never start a model stronger than the
  session on your own initiative.
- Long, mechanical, well-specified work can go to one cheaper agent with a full spec.
  Deterministic work goes to a command or a script, never to an agent.
- `/mx:coordinate` holds the rules for parallel work.

## 9. Repo memory

- `docs/lessons.md` holds the traps already found in a repo. Read it before changing code
  there, and add to it with `/mx:lesson` when a surprise costs real time.
- `docs/roadmap.md` is the task list. Keep it current with `/mx:roadmap`.

## 10. Windows and PowerShell

- The default shell is Windows PowerShell 5.1. It has no `&&`, `||`, ternary or `??`.
  Chain with `;`, and run a step only on success with `if ($?) { ... }`.
- Write a multi-line argument as a single-quoted here-string, `@'` to `'@`, with the closing
  `'@` at column 0.
- The Bash tool is Git Bash. Use POSIX syntax there, and forward slashes in paths.
- `python` and `python3` on PATH are Microsoft Store stubs. Use `uv run`, `uvx` or `py`.

***

## Stack

Python, managed with **uv** (never pip). **Ruff** lints and formats. **pytest** runs the
tests.
