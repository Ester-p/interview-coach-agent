import logging
import uuid
from urllib.parse import urlparse

import httpx
from a2a.client import ClientConfig, create_client
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, Message, Part, Role, SendMessageRequest
from google.protobuf.json_format import MessageToDict


async def send(url: str, authorization: str, text: str, timeout: float = 10) -> list[dict]:
    """Send one message to another agent with an A2A 0.3 card."""
    card = AgentCard(
        name="peer", description="peer", version="1.0",
        capabilities=AgentCapabilities(streaming=False),
        default_input_modes=["text/plain"], default_output_modes=["text/plain"],
        supported_interfaces=[AgentInterface(url=url, protocol_binding="JSONRPC", protocol_version="0.3")],
    )
    message = Message(message_id=str(uuid.uuid4()), role=Role.ROLE_USER, parts=[Part(text=text)])
    async with httpx.AsyncClient(headers={"Authorization": authorization}, timeout=timeout) as http:
        client = await create_client(card, client_config=ClientConfig(httpx_client=http, streaming=False))
        return [MessageToDict(r) async for r in client.send_message(SendMessageRequest(message=message))]


async def broadcast(peers: list, text: str, limits: dict) -> None:
    for peer in peers[: limits["max_outgoing_messages"]]:
        try:
            url = peer["url"]
            if urlparse(url).scheme != "https":
                continue
            await send(url, peer["authorization"], text, limits["send_timeout_seconds"])
        except Exception as error:  # one dead peer must not fail our turn
            logging.warning("peer failed: %s", type(error).__name__)
