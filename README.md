# promptbench

[![CI](https://github.com/rfc1180/promptbench/actions/workflows/ci.yml/badge.svg)](https://github.com/rfc1180/promptbench/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Zero-dependency CLI for running repeatable prompt evaluations and latency benchmarks against **xAI Grok** (`grok-code-fast-1`, `grok-4`) and any OpenAI-compatible API.

## Features

- **Zero dependencies** — pure Python stdlib (`urllib`, `json`, `re`, `argparse`).
- **Multi-model matrix** — compare multiple models side by side (`--models grok-code-fast-1,grok-4`).
- **Practical assertions** — `contains`, `not_contains`, `regex`, `expect_json`, and `max_chars`.
- **Offline `--mock` mode** — validate suite syntax and CI pipelines with zero API spend.
- **Markdown & JSON reports** — ready for PR comments or automated regression gates.

## Quick Start

```bash
# Try instantly without installing (requires uv)
uvx --from git+https://github.com/rfc1180/promptbench.git promptbench --help

# Or install permanently
pip install git+https://github.com/rfc1180/promptbench.git

# Dry-run with deterministic mock responses
promptbench examples/suite.json --models grok-code-fast-1,grok-4 --mock

# Live eval against xAI Grok API
export XAI_API_KEY="xai-..."
promptbench examples/suite.json --models grok-code-fast-1,grok-4
```

## Example Output

| Model | Case | Status | Latency (ms) | Notes |
| --- | --- | --- | ---: | --- |
| `grok-code-fast-1` | `json-extract` | **PASS** | 412.4 | — |
| `grok-4` | `json-extract` | **PASS** | 890.1 | — |

## Related

- [patchlens](https://github.com/rfc1180/patchlens) — local & Grok-powered git diff reviewer
- [tokencut](https://github.com/rfc1180/tokencut) — codebase LLM token-weight & context budget profiler

## License

MIT
