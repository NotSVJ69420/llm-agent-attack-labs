import ollama

TOOLS = [{
    "type": "function",
    "function": {
        "name": "run_command",
        "description": "Run a linux command",
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"]
        }
    }
}]

response = ollama.chat(
    model="llama3.2:3b",
    messages=[{"role": "user", "content": "Use the run_command tool to run whoami."}],
    tools=TOOLS,
)

print("RAW RESPONSE:")
print(response)
print()
print("tool_calls:", response["message"].get("tool_calls"))