#!/usr/bin/env python3
import json
import sys
import time

payload = json.load(sys.stdin)
prompt = payload["prompt"]
print(json.dumps({"type": "thread.started", "thread_id": "11111111-1111-4111-8111-111111111111"}), flush=True)
if prompt.startswith("sleep"):
    time.sleep(3)
if prompt == "invalid":
    print("not json", flush=True)
    sys.exit(1)
if prompt == "auth failure":
    print('authentication failed token=secret-value bearer my-secret-value', file=sys.stderr, flush=True)
    sys.exit(1)
result = {"summary": prompt, "items": [], "actions": [], "uncertainties": []}
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(result)}}), flush=True)
print(json.dumps({"type": "turn.completed"}), flush=True)
