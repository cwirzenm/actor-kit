# actor-kit

Shared helpers for Apify Actors written in Python. Four modules:

| Module | What it does |
|---|---|
| `actors` | Runs another Actor, with fallbacks |
| `llm` | `generate` and `decide` over OpenAI |
| `billing` | `is_paying` and `charge` for pay-per-event Actors |
| `testing` | `FakeLLM` for an Actor's tests |

An Actor pins one tagged release as a uv git dependency:

```toml
[tool.uv.sources]
actor-kit = { git = "https://github.com/<owner>/actor-kit", tag = "v0.1.0" }
```
