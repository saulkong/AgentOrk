#!/usr/bin/env python3
"""Mock CLI agent for examples and tests — echoes enriched JSON to stdout."""

import json
import os
import sys


def main() -> None:
    input_file = os.environ.get("AGENTORK_INPUT_FILE")
    data: dict = {}
    if input_file and os.path.exists(input_file):
        with open(input_file, encoding="utf-8") as f:
            data = json.load(f)
    node_id = os.environ.get("AGENTORK_NODE_ID", "unknown")
    agent_name = sys.argv[1] if len(sys.argv) > 1 else "mock"
    out = {
        "agent": agent_name,
        "node_id": node_id,
        "input": data,
        "result": f"processed by {agent_name}",
    }
    if agent_name == "verifier":
        out["passed"] = True
    print(json.dumps(out))


if __name__ == "__main__":
    main()
