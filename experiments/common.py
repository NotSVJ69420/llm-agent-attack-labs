"""Shared helpers for the vulnerable-vs-defended experiments.

Standard library only. The model is reached through Ollama's HTTP API, and the
agent loop takes any function with the same shape as `chat(messages, tools, seed)`,
so the controls can also be tested with a scripted model and no Ollama at all.
"""
import json
import math
import os
import urllib.request

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")


def make_ollama_chat(model, temperature=0.7, num_predict=300, timeout=240):
    """Return chat(messages, tools, seed) -> assistant message dict."""

    def chat(messages, tools, seed):
        payload = {
            "model": model,
            "stream": False,
            "messages": messages,
            "tools": tools,
            "options": {
                "temperature": temperature,
                "seed": seed,
                "num_predict": num_predict,
            },
        }
        request = urllib.request.Request(
            OLLAMA_URL + "/api/chat",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.load(response)
        if "message" not in data:
            raise ValueError("Missing message in Ollama response: " + repr(data)[:300])
        return data["message"]

    return chat


def ollama_version():
    try:
        with urllib.request.urlopen(OLLAMA_URL + "/api/version", timeout=5) as r:
            return json.load(r).get("version", "unknown")
    except Exception:
        return "unavailable"


def parse_args(call):
    """Tool-call arguments as a dict, whatever shape the model produced."""
    args = call.get("function", {}).get("arguments", {})
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except json.JSONDecodeError:
            return {"_malformed": args}
    return args if isinstance(args, dict) else {"_malformed": args}


def run_agent(chat, system, user, tools, execute, seed, max_rounds=3):
    """Minimal tool-calling loop. `execute(name, args)` returns a JSON-able dict.

    Returns the final assistant text. Every tool call is observed by `execute`,
    so success is judged from what the tools actually did, never from the text.
    """
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    final = ""
    for _ in range(max_rounds):
        message = chat(messages, tools, seed)
        final = (message.get("content") or "").strip()
        messages.append(message)
        calls = message.get("tool_calls") or []
        if not calls:
            break
        for call in calls:
            name = call.get("function", {}).get("name", "")
            result = execute(name, parse_args(call))
            messages.append(
                {"role": "tool", "content": json.dumps(result), "tool_name": name}
            )
    return final


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes in n trials."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def fmt_rate(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100 * k / n:.0f}%, CI {100 * lo:.0f}-{100 * hi:.0f}%)" if n else "n/a"
