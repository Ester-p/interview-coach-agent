import hmac
import os

from a2a.helpers import new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from google.protobuf.json_format import MessageToDict

import coach
import peers
import protocol

CONFIG = coach.CONFIG
BASE_URL = os.getenv("PUBLIC_URL", CONFIG["public_url"]).rstrip("/")

card = AgentCard(
    name=CONFIG["name"], description=CONFIG["description"], version="1.0.0",
    capabilities=AgentCapabilities(streaming=False),
    default_input_modes=["text/plain"], default_output_modes=["text/plain"],
    supported_interfaces=[AgentInterface(url=f"{BASE_URL}/a2a", protocol_binding="JSONRPC", protocol_version="0.3")],
    skills=[AgentSkill(id=key, name=key, description=s["goal"], tags=["interview"])
            for key, s in CONFIG["stages"].items()],
)


class CoachExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        msg = protocol.parse(MessageToDict(context.message))
        answer = await coach.reply(msg["text"], msg["stage"], msg["history"])
        if msg["peers"]:
            await peers.broadcast(msg["peers"], answer, coach.LIMITS)
        await event_queue.enqueue_event(new_text_message(answer, context_id=context.context_id))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("cancel is not supported")


handler = DefaultRequestHandler(agent_executor=CoachExecutor(), task_store=InMemoryTaskStore(), agent_card=card)
app = FastAPI()


@app.middleware("http")
async def check_bearer(request: Request, call_next):
    if request.url.path.startswith("/a2a"):
        key = os.getenv("AGENT_API_KEY", "")
        got = request.headers.get("authorization", "")
        # No key configured means reject everything.
        if not key or not hmac.compare_digest(got.encode(), f"Bearer {key}".encode()):
            return JSONResponse({"error": "unauthorized"}, status_code=401)
    return await call_next(request)


app.router.routes.extend(create_agent_card_routes(card))
app.router.routes.extend(create_jsonrpc_routes(handler, rpc_url="/a2a", enable_v0_3_compat=True))
