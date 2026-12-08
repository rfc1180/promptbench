from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from typing import Optional, Sequence

from . import __version__
from .runner import format_markdown_report, load_suite, run_suite


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="promptbench",
        description="Zero-dependency prompt eval & latency benchmark runner for xAI Grok and OpenAI-compatible APIs.",
    )
    parser.add_argument("suite", help="Path to JSON test suite file")
    parser.add_argument(
        "--models",
        default="grok-code-fast-1",
        help="Comma-separated list of models to compare (default: grok-code-fast-1)",
    )
    parser.add_argument("--provider", choices=("xai", "openai"), default="xai")
    parser.add_argument("--base-url", help="Custom OpenAI-compatible API base URL")
    parser.add_argument("--mock", action="store_true", help="Run deterministic offline mock responses")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    try:
        cases = load_suite(args.suite)
        results = run_suite(
            cases=cases,
            models=models,
            provider=args.provider,
            base_url=args.base_url,
            mock_mode=args.mock,
        )
    except Exception as exc:
        print(f"promptbench error: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps([asdict(r) for r in results], indent=2))
    else:
        print(format_markdown_report(results))

    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
