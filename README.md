# actor-kit

Shared helpers for Apify Actors written in Python. Four modules:

| Module | What it does |
|---|---|
| `actors` | Runs another Actor and returns its dataset items |
| `llm` | `generate` and `decide` over OpenAI |
| `billing` | `is_paying` and `charge` for pay-per-event Actors |
| `testing` | `FakeLLM` for an Actor's tests |

`actor_kit.testing` imports pytest, so import it from tests only. Call the LLM through the module, as `llm.generate(...)` and `llm.decide(...)`. Do not import
the names: `FakeLLM` replaces the module's attributes, and an imported name escapes it.

An Actor pins one tagged release as a uv git dependency:

```toml
[project]
dependencies = ["actor-kit"]

[tool.uv.sources]
actor-kit = { git = "https://github.com/cwirzenm/actor-kit", tag = "v0.1.0" }
```

`uv add git+https://github.com/cwirzenm/actor-kit --tag v0.1.0` writes both entries.
