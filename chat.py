"""Practice from the terminal:  python chat.py https://MY-HOST/a2a"""
import asyncio
import os
import sys

import peers


async def main(url: str) -> None:
    auth = f"Bearer {os.environ['AGENT_API_KEY']}"
    history, stage = "", "hr"
    print("Switch stage: /hr /manager /technical /lld")
    while (line := input("\n> ").strip()) not in ("", "exit"):
        if line.startswith("/"):
            stage = line[1:]
            line = "Ask me the first question."
        replies = await peers.send(url, auth, f"{history}\nCandidate: {line}"[-3500:] + f"\nstage={stage}", timeout=40)
        answer = "".join(p.get("text", "") for r in replies for p in r.get("message", {}).get("parts", []))
        print(answer)
        history = f"{history}\nCandidate: {line}\nCoach: {answer}"[-3000:]


asyncio.run(main(sys.argv[1]))
