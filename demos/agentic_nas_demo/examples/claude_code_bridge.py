"""Run one NAS role through Claude Code and save its payload and usage."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess


FACT_FIELDS = {
    "oom_arch_ids": {"type": "array", "items": {"type": "string"}},
    "diverged_arch_ids": {"type": "array", "items": {"type": "string"}},
    "infra_flake_retries": {"type": "integer", "minimum": 0},
}
FACT_SCHEMA = {
    "type": "object",
    "properties": FACT_FIELDS,
    "required": list(FACT_FIELDS),
    "additionalProperties": False,
}


def bridge(
    role: str, source: dict, model: str | None, output_dir: Path, timeout: float,
) -> tuple[dict, dict]:
    if role == "agent_a":
        schema = FACT_SCHEMA
        iteration = source["iteration"]
        context = {"failed": source["failed"], "infra_flake_retries": source["infra_flake_retries"]}
        instruction = (
            "You are the NAS evaluation operator. Extract candidate IDs whose failure codes "
            "are oom and nan_divergence into their respective arrays. Copy the infrastructure "
            "retry count exactly. A timeout is not an OOM or a divergence."
        )
    else:
        schema_path = Path(__file__).with_name("agent_b_actions.schema.json")
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        # Claude Code's schema validator rejects the sample's draft 2020-12 URI.
        schema.pop("$schema", None)
        value_schema = schema["properties"]["actions"]["items"]["properties"]["value"]
        value_schema["anyOf"] = [{"type": kind} for kind in value_schema.pop("type")]
        iteration = source["iteration"]
        context = source
        instruction = (
            "You are the NAS architecture policy. Return exactly requested_action_count "
            "distinct, single-field mutations. Select parents from pareto_frontier using "
            "evaluation.arch_id. Follow allowed_action_schema and prioritize frontier gaps. "
            "For block use a null target_index. For cell/op use a zero-based layer index."
        )

    prompt = instruction + "\n\n" + json.dumps(context, ensure_ascii=False)
    command = [
        "claude", "-p", "--safe-mode", "--strict-mcp-config", "--tools", "",
        "--no-session-persistence", "--output-format", "json",
        "--json-schema", json.dumps(schema),
    ]
    if model is not None:
        command.extend(("--model", model))
    # Restrict the working directory and pass the selected payload over stdin.
    process = subprocess.run(
        command, cwd=output_dir, input=prompt, stdout=subprocess.PIPE,
        text=True, encoding="utf-8", timeout=timeout, check=False,
    )
    if not process.stdout and process.returncode:
        raise ValueError(f"Claude Code exited with {process.returncode}")
    envelope = json.loads(process.stdout)
    if process.returncode or envelope.get("is_error"):
        raise ValueError(envelope.get("result") or f"Claude Code exited with {process.returncode}")
    payload = envelope.get("structured_output")
    if not isinstance(payload, dict):
        raise ValueError("Claude Code returned no structured_output")

    if role == "agent_a":
        expected = {
            "oom_arch_ids": sorted(key for key, code in source["failed"].items() if code == "oom"),
            "diverged_arch_ids": sorted(
                key for key, code in source["failed"].items() if code == "nan_divergence"
            ),
            "infra_flake_retries": source["infra_flake_retries"],
        }
        normalized = {
            **payload, "oom_arch_ids": sorted(payload["oom_arch_ids"]),
            "diverged_arch_ids": sorted(payload["diverged_arch_ids"]),
        }
        if normalized != expected:
            raise ValueError("Agent A output disagrees with the evaluator receipt")
        payload = {"iteration": iteration, **normalized}
    elif not isinstance(payload.get("actions"), list) or len(payload["actions"]) != source["requested_action_count"]:
        raise ValueError("Agent B returned the wrong number of actions")

    usage = envelope["usage"]
    metrics = {
        "iteration": iteration,
        "role": role,
        "model": ", ".join(envelope.get("modelUsage", {})) or model or "unknown",
        "prompt_tokens": usage["input_tokens"] + (usage.get("cache_creation_input_tokens") or 0)
        + (usage.get("cache_read_input_tokens") or 0),
        "completion_tokens": usage["output_tokens"],
        "latency_ms": envelope["duration_ms"],
        "prompt_hash": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
    }
    return payload, metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("agent_a", "agent_b"))
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--model")
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        source = json.loads(args.input.read_text(encoding="utf-8"))
        stem = f"{args.role}_{source['iteration']:02d}"
        targets = [args.out_dir / f"{stem}_{suffix}.json" for suffix in ("response", "usage")]
        if any(path.exists() for path in targets):
            raise ValueError("Output already exists. Use a separate output directory for a retry.")
        payload, usage = bridge(args.role, source, args.model, args.out_dir, args.timeout)
        for path, contents in zip(targets, (payload, usage)):
            path.write_text(json.dumps(contents, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, KeyError, TypeError, ValueError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
