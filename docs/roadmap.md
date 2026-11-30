# Roadmap - actor-kit v0.1.0

**Status**: Repo created; no modules yet

---

## Now

### p0 - Must have

- [ ] `actors`: `run` calls one Actor and falls back to the next, with tests; add `apify`
- [ ] `llm`: `generate` and `decide` over OpenAI, with tests; add `openai`
- [ ] `billing`: `is_paying` and `charge`, with tests
- [ ] `testing`: `FakeLLM`, with tests
- [ ] Publish v0.1.0: a public GitHub repo, a pull request, then tag `v0.1.0` on `main`

### p1 - Should have

- [ ] Set the coverage floor with `mx validate --ratchet` once the first tests pass

---

## Later

### p2 - Can wait

*None*

---

## Blocked

*None*

<!--
- [!] Task name *(branch: feature/x)*
  - **Blocker**: what is in the way
  - **Unblocks when**: what has to happen
-->

---

## Done

*Finished items move here, newest first*

<!--
- [x] Task name *(PR #12, 2026-01-31)*
-->

---

## Keys

```
[ ]  Not started
[>]  In progress — include the branch and the date started
[x]  Done — include the pull request and the date
[!]  Blocked — include the blocker

p0  Must have for this milestone
p1  Should have
p2  Can wait
```

A task is ready to build when it has sub-tasks or is specific enough to verify. A task
that is still a wish ("add caching") needs `/mx:interview` first.
