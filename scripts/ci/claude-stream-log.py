#!/usr/bin/env python3
"""Turn Claude Code's stream-json output into a readable CI log.

    claude -p "…" --output-format stream-json --verbose | python3 scripts/ci/claude-stream-log.py TRANSCRIPT

Every line is saved to TRANSCRIPT; the log gets one line per assistant message and tool
call, then the final result with turns, duration and cost. Exits 1 when the run ended
with an error or without a result.
"""
import json
import sys


def short(text, limit=240):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def describe(tool):
    name, args = tool.get("name", "?"), tool.get("input") or {}
    for key in ("command", "file_path", "pattern", "path", "url", "description"):
        if key in args:
            return f"{name}: {short(args[key])}"
    return name


def main():
    transcript = open(sys.argv[1], "w", encoding="utf-8") if len(sys.argv) > 1 else None
    result = None
    for line in sys.stdin:
        if transcript:
            transcript.write(line)
            transcript.flush()
        try:
            event = json.loads(line)
        except ValueError:
            print(short(line), flush=True)
            continue
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            print(f"· Claude Code {event.get('claude_code_version', '')}, model {event.get('model', '?')}", flush=True)
        elif kind == "assistant":
            for block in event.get("message", {}).get("content", []):
                if block.get("type") == "text" and block.get("text", "").strip():
                    print(f"▸ {short(block['text'], 400)}", flush=True)
                elif block.get("type") == "tool_use":
                    print(f"  → {describe(block)}", flush=True)
        elif kind == "result":
            result = event
    if transcript:
        transcript.close()
    if not result:
        print("::error::Claude Code ended without a result")
        return 1
    print("\n" + (result.get("result") or "").strip())
    print(
        f"\n· {result.get('subtype')}: {result.get('num_turns', '?')} turns, "
        f"{round((result.get('duration_ms') or 0) / 60000, 1)} min, "
        f"${result.get('total_cost_usd', 0):.2f}"
    )
    if result.get("is_error") or result.get("subtype") != "success":
        print(f"::error::Claude Code run failed ({result.get('subtype')})")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
