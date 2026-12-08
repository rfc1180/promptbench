from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

PROVIDER_URLS = {
    "xai": ("https://api.x.ai/v1", "XAI_API_KEY"),
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
}


@dataclass
class TestCase:
    id: str
    prompt: str
    system: str = ""
    contains: List[str] = field(default_factory=list)
    not_contains: List[str] = field(default_factory=list)
    regex: Optional[str] = None
    expect_json: bool = False
    max_chars: Optional[int] = None


@dataclass
class CaseResult:
    case_id: str
    model: str
    passed: bool
    latency_ms: float
    output: str
    failures: List[str] = field(default_factory=list)


def load_suite(path: str) -> List[TestCase]:
    with open(path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    cases_raw = raw.get("cases", raw) if isinstance(raw, dict) else raw
    if not isinstance(cases_raw, list):
        raise ValueError("Suite file must contain a JSON array or an object with a 'cases' list")

    cases: List[TestCase] = []
    for idx, item in enumerate(cases_raw):
        cases.append(
            TestCase(
                id=str(item.get("id") or f"case-{idx + 1}"),
                prompt=str(item["prompt"]),
                system=str(item.get("system") or ""),
                contains=list(item.get("contains") or []),
                not_contains=list(item.get("not_contains") or []),
                regex=item.get("regex"),
                expect_json=bool(item.get("expect_json", False)),
                max_chars=item.get("max_chars"),
            )
        )
    return cases


def evaluate_output(case: TestCase, output: str) -> List[str]:
    failures: List[str] = []
    lower_out = output.lower()
    for needle in case.contains:
        if needle.lower() not in lower_out:
            failures.append(f"missing substring: {needle!r}")
    for forbidden in case.not_contains:
        if forbidden.lower() in lower_out:
            failures.append(f"forbidden substring present: {forbidden!r}")
    if case.regex and not re.search(case.regex, output, flags=re.MULTILINE):
        failures.append(f"regex did not match: {case.regex!r}")
    if case.expect_json:
        text = output.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if len(lines) >= 2 and lines[-1].strip() == "```":
                text = "\n".join(lines[1:-1]).strip()
        try:
            json.loads(text)
        except json.JSONDecodeError as exc:
            failures.append(f"invalid JSON: {exc.msg}")
    if case.max_chars is not None and len(output) > case.max_chars:
        failures.append(f"output too long: {len(output)} > {case.max_chars} chars")
    return failures


def call_model(
    case: TestCase,
    model: str,
    provider: str = "xai",
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    mock_mode: bool = False,
    timeout: int = 45,
) -> tuple[str, float]:
    t0 = time.perf_counter()
    if mock_mode:
        if case.expect_json:
            payload = {"ok": True, "case": case.id, "tags": case.contains}
            out = json.dumps(payload)
        else:
            joined = " ".join(case.contains) if case.contains else "ok"
            out = f"[mock:{model}] {joined}"
        return out, round((time.perf_counter() - t0) * 1000.0, 2)

    default_url, env_var = PROVIDER_URLS.get(provider, ("https://api.x.ai/v1", "XAI_API_KEY"))
    resolved_url = (base_url or os.environ.get("PROMPTBENCH_BASE_URL") or default_url).rstrip("/")
    resolved_key = api_key or os.environ.get(env_var) or os.environ.get("PROMPTBENCH_API_KEY")
    if not resolved_key:
        raise RuntimeError(f"Missing API key ({env_var}). Set it or run with --mock.")

    messages: List[Dict[str, str]] = []
    if case.system:
        messages.append({"role": "system", "content": case.system})
    messages.append({"role": "user", "content": case.prompt})

    body = json.dumps({"model": model, "temperature": 0.0, "messages": messages}).encode("utf-8")
    req = urllib.request.Request(
        url=f"{resolved_url}/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {resolved_key}",
            "User-Agent": "promptbench/0.1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:240]
        raise RuntimeError(f"API HTTP {exc.code}: {detail}") from exc

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    content = str(data["choices"][0]["message"]["content"])
    return content, latency_ms


def run_suite(
    cases: List[TestCase],
    models: List[str],
    provider: str = "xai",
    base_url: Optional[str] = None,
    mock_mode: bool = False,
) -> List[CaseResult]:
    results: List[CaseResult] = []
    for model in models:
        for case in cases:
            out, latency_ms = call_model(
                case=case,
                model=model,
                provider=provider,
                base_url=base_url,
                mock_mode=mock_mode,
            )
            failures = evaluate_output(case, out)
            results.append(
                CaseResult(
                    case_id=case.id,
                    model=model,
                    passed=len(failures) == 0,
                    latency_ms=latency_ms,
                    output=out,
                    failures=failures,
                )
            )
    return results


def format_markdown_report(results: List[CaseResult]) -> str:
    lines = [
        "| Model | Case | Status | Latency (ms) | Notes |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for r in results:
        status = "PASS" if r.passed else "FAIL"
        notes = "; ".join(r.failures) if r.failures else "—"
        lines.append(f"| `{r.model}` | `{r.case_id}` | **{status}** | {r.latency_ms:.1f} | {notes} |")

    passed = sum(1 for r in results if r.passed)
    total = len(results)
    avg_ms = (sum(r.latency_ms for r in results) / total) if total else 0.0
    lines.append("")
    lines.append(f"**Summary:** {passed}/{total} passed (avg {avg_ms:.1f} ms)")
    return "\n".join(lines)
