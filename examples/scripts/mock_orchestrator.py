#!/usr/bin/env python3
"""Mock orchestrator — emits task list for parallel workers."""

import json
import os
import sys


def main() -> None:
    out = {
        "tasks": [
            {"id": "t1", "target_node": "security_scan", "item": "check auth"},
            {"id": "t2", "target_node": "style_scan", "item": "check style"},
        ],
        "repo_path": "/tmp/demo-repo",
    }
    print(json.dumps(out))


if __name__ == "__main__":
    main()
