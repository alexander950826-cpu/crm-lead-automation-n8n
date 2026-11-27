#!/usr/bin/env python3
"""Static checks for the n8n workflow exports in ./workflows.

Checks:
  1. Every file is valid JSON with "nodes" and "connections".
  2. Node names are unique and every connection points to an existing node.
  3. No real secrets: credentials use REEMPLAZAR_ placeholders and no
     API-key-looking strings appear anywhere in the file.
  4. Every node except triggers and sticky notes is reachable from a trigger.

Usage:  python3 scripts/validate_workflows.py
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SECRET_PATTERNS = [
    r"AIza[0-9A-Za-z_\-]{30,}",      # Google API key
    r"sk-[A-Za-z0-9]{20,}",          # OpenAI style key
    r"sk-ant-[A-Za-z0-9\-]{20,}",    # Anthropic key
    r"\d{8,10}:[A-Za-z0-9_\-]{35}",  # Telegram bot token
    r"ya29\.[0-9A-Za-z_\-]+",        # Google OAuth access token
]
TRIGGER_HINTS = ("webhook", "trigger", "Trigger")


def check(path: pathlib.Path) -> list[str]:
    errors = []
    raw = path.read_text(encoding="utf-8")
    try:
        wf = json.loads(raw)
    except json.JSONDecodeError as e:
        return [f"invalid JSON: {e}"]

    nodes = wf.get("nodes", [])
    conns = wf.get("connections", {})
    names = [n["name"] for n in nodes]
    if len(names) != len(set(names)):
        errors.append("duplicate node names")
    name_set = set(names)

    graph = {}
    for src, kinds in conns.items():
        if src not in name_set:
            errors.append(f"connection from unknown node '{src}'")
        for kind, outputs in kinds.items():
            for out in outputs:
                for c in out or []:
                    if c["node"] not in name_set:
                        errors.append(f"'{src}' connects to unknown node '{c['node']}'")
                    graph.setdefault(src, set()).add(c["node"])
                    if kind != "main":  # AI sub-nodes: treat as reachable with their parent
                        graph.setdefault(c["node"], set()).add(src)

    for n in nodes:
        for cred_type, cred in (n.get("credentials") or {}).items():
            if not str(cred.get("id", "")).startswith("REEMPLAZAR"):
                errors.append(f"node '{n['name']}' has a real credential id ({cred_type})")
    for pat in SECRET_PATTERNS:
        if re.search(pat, raw):
            errors.append(f"possible secret matching /{pat}/")

    triggers = [n["name"] for n in nodes if any(h in n["type"] for h in TRIGGER_HINTS)]
    seen, stack = set(triggers), list(triggers)
    while stack:
        for nxt in graph.get(stack.pop(), ()):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    for n in nodes:
        if n["type"] != "n8n-nodes-base.stickyNote" and n["name"] not in seen:
            errors.append(f"node '{n['name']}' is not connected to any trigger")
    return errors


def main() -> int:
    files = sorted((ROOT / "workflows").glob("*.json"))
    failed = False
    for f in files:
        errs = check(f)
        status = "OK " if not errs else "ERR"
        print(f"[{status}] {f.relative_to(ROOT)}")
        for e in errs:
            print(f"      - {e}")
        failed |= bool(errs)
    return 1 if failed or not files else 0


if __name__ == "__main__":
    sys.exit(main())
