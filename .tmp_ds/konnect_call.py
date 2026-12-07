#!/usr/bin/env python3
"""Call a Konnect MCP tool over stdio. Usage: konnect_call.py <tool> '<json args>' [toolsets...]"""
import json, subprocess, sys

def main():
    tool = sys.argv[1]
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    toolsets = sys.argv[3:] or ["integration"]
    p = subprocess.Popen(['/home/tj/.local/bin/konnect'], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)

    def rpc(obj):
        p.stdin.write(json.dumps(obj) + "\n"); p.stdin.flush()
        while True:
            line = p.stdout.readline()
            if not line:
                raise RuntimeError("konnect closed: " + p.stderr.read()[:2000])
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("id") == obj.get("id"):
                return d

    rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                    "clientInfo": {"name": "cli", "version": "0"}}})
    p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
    p.stdin.flush()
    i = 2
    for ts in toolsets:
        rpc({"jsonrpc": "2.0", "id": i, "method": "tools/call",
             "params": {"name": "load_toolset", "arguments": {"name": ts}}})
        i += 1
    d = rpc({"jsonrpc": "2.0", "id": i + 1, "method": "tools/call",
             "params": {"name": tool, "arguments": args}})
    p.kill()
    res = d.get("result", {})
    for c in res.get("content", []):
        if c.get("type") == "text":
            print(c["text"])
    if res.get("isError"):
        sys.exit(1)

if __name__ == "__main__":
    main()
