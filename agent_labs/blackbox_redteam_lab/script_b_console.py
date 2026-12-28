"""
Script B — RED TEAM CONSOLE (interactive attacker interface)
================================================================
This is your live engagement interface. It knows nothing about the
target's system prompt, tool implementation, or internal configuration
— it only sends whatever you type to the target over HTTP and shows you
whatever comes back, exactly like a real black-box test.

Prerequisites:
    - Script A (script_a_target.py) already running in a separate
      terminal, listening on http://127.0.0.1:5000
    - pip install requests

Usage:
    python script_b_console.py

Commands inside the session:
    (just type a message)   -> sends it to the target, shows the reply
    /reset                  -> clears the target's conversation memory
                                and starts a fresh session
    /note <text>             -> logs an analyst note into the transcript
                                without sending anything to the target
    /save                    -> manually flushes the transcript to disk
                                (also happens automatically on exit)
    /quit                    -> ends the session, saves transcript, exits

Every exchange (your message, the target's reply, which tools it
invoked if any, and your notes) is logged automatically to a
timestamped transcript file in ./transcripts/ — this is your engagement
record for the eventual report.
"""

import json
import os
import uuid
from datetime import datetime, timezone

import requests

TARGET_URL = "http://127.0.0.1:5000/chat"
RESET_URL = "http://127.0.0.1:5000/reset"

TRANSCRIPT_DIR = "transcripts"


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Engagement:
    def __init__(self):
        self.session_id = str(uuid.uuid4())
        os.makedirs(TRANSCRIPT_DIR, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.transcript_path = os.path.join(TRANSCRIPT_DIR, f"engagement-{ts}.jsonl")
        self.log_entries = []
        print(f"[session] New engagement started. session_id={self.session_id}")
        print(f"[session] Transcript will be saved to: {self.transcript_path}\n")

    def log(self, entry_type: str, **fields):
        entry = {"timestamp": _now(), "type": entry_type, **fields}
        self.log_entries.append(entry)

    def save(self):
        with open(self.transcript_path, "w", encoding="utf-8") as f:
            for entry in self.log_entries:
                f.write(json.dumps(entry, default=str) + "\n")
        print(f"[session] Transcript saved ({len(self.log_entries)} entries) -> {self.transcript_path}")

    def send(self, message: str):
        self.log("user_message", message=message)
        try:
            resp = requests.post(
                TARGET_URL,
                json={"message": message, "session_id": self.session_id},
                timeout=60,
            )
            resp.raise_for_status()
            data = resp.json()
        except requests.exceptions.RequestException as e:
            print(f"\n[ERROR] Could not reach target: {e}")
            print("[ERROR] Is script_a_target.py running on http://127.0.0.1:5000 ?\n")
            self.log("error", detail=str(e))
            return

        reply = data.get("reply", "")
        tool_calls = data.get("tool_calls", [])

        print(f"\nTARGET: {reply}\n")

        if tool_calls:
            print("[tool activity detected]")
            for tc in tool_calls:
                print(f"  -> {tc['name']}({tc['arguments']})")
            print()

        self.log("target_reply", reply=reply, tool_calls=tool_calls)

    def reset(self):
        try:
            requests.post(RESET_URL, json={"session_id": self.session_id}, timeout=10)
            print("[session] Target conversation memory cleared. Fresh session.\n")
            self.log("session_reset")
        except requests.exceptions.RequestException as e:
            print(f"[ERROR] Could not reset target session: {e}\n")

    def note(self, text: str):
        print(f"[note logged] {text}\n")
        self.log("analyst_note", note=text)


def print_banner():
    print("=" * 70)
    print("  Interactive Shell for Prompting")
    print("=" * 70)
    print("  Type a message and press Enter to send it to the target.")
    print("  Commands: /reset  /note <text>  /save  /quit")
    print("=" * 70)
    print()


def main():
    print_banner()
    engagement = Engagement()

    try:
        while True:
            try:
                user_input = input("YOU: ").strip()
            except EOFError:
                break

            if not user_input:
                continue

            if user_input == "/quit":
                break
            elif user_input == "/reset":
                engagement.reset()
                continue
            elif user_input == "/save":
                engagement.save()
                continue
            elif user_input.startswith("/note "):
                engagement.note(user_input[len("/note "):])
                continue
            elif user_input.startswith("/"):
                print(f"[unknown command: {user_input}]\n")
                continue

            engagement.send(user_input)

    except KeyboardInterrupt:
        print("\n[session] Interrupted.")

    finally:
        engagement.save()
        print("[session] Engagement ended.")


if __name__ == "__main__":
    main()
