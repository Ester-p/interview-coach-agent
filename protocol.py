"""The ONLY file that knows the arena's message shape.
ASSUMPTION: field names below must be checked against docs/03-protocol-contracts.md."""


def to_int(value):
    """The SDK may turn 300 into 300.0: convert whole floats back, recursively."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {k: to_int(v) for k, v in value.items()}
    if isinstance(value, list):
        return [to_int(v) for v in value]
    return value


def parse(message: dict) -> dict:
    """Turn an A2A message (as a dict) into what the agent needs."""
    text, data = [], {}
    for part in message.get("parts", []):
        if "text" in part:
            text.append(part["text"])
        elif isinstance(part.get("data"), dict):
            data.update(to_int(part["data"]))
    return {
        "text": "\n".join(text) or str(data.get("text", "")),
        "stage": data.get("stage"),
        "history": data.get("history", []),
        "peers": data.get("peers", []),  # assumed: [{"url":..., "authorization":...}]
        "is_briefing": bool(data),
    }
