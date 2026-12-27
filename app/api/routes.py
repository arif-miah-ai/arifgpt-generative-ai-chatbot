import json
import logging
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import StreamingResponse
from app.core.security import require_api_key, workspace_owner
from app.core.errors import AppError
from app.schemas import SessionCreate, SessionView, MessageView, ChatRequest, ChatResponse

log = logging.getLogger(__name__)
router = APIRouter(prefix="/v1")

@router.get("/metadata", dependencies=[Depends(require_api_key)])
def metadata(request: Request):
    s = request.app.state.settings
    return {"model":s.groq_model,"provider":"groq","temperature":s.temperature,
            "max_tokens":s.max_completion_tokens,"memory_max_turns":s.memory_max_turns,
            "provider_configured":s.provider_ready}

@router.get("/sessions", response_model=list[SessionView])
def sessions(request: Request, owner: str = Depends(workspace_owner)):
    return request.app.state.store.list(owner)

@router.post("/sessions", response_model=SessionView, status_code=201)
def create(body: SessionCreate, request: Request, owner: str = Depends(workspace_owner)):
    return request.app.state.store.create(owner,body.title)

@router.patch("/sessions/{sid}", response_model=SessionView)
def rename(sid: str, body: SessionCreate, request: Request, owner: str = Depends(workspace_owner)):
    return request.app.state.store.rename(owner,sid,body.title)

@router.delete("/sessions/{sid}", status_code=204)
def delete(sid: str, request: Request, owner: str = Depends(workspace_owner)):
    request.app.state.store.delete(owner,sid)
    return Response(status_code=204)

@router.get("/sessions/{sid}/messages", response_model=list[MessageView])
def messages(sid: str, request: Request, owner: str = Depends(workspace_owner)):
    return request.app.state.store.history(owner,sid)

@router.delete("/sessions/{sid}/messages", status_code=204)
def clear(sid: str, request: Request, owner: str = Depends(workspace_owner)):
    request.app.state.store.clear(owner,sid)
    return Response(status_code=204)

@router.post("/chat", response_model=ChatResponse)
def chat(body: ChatRequest, request: Request, owner: str = Depends(workspace_owner)):
    service = request.app.state.chat
    prepared = service.prepare(owner,body)
    for event in service.events(owner,body,prepared):
        if event["type"] == "done":
            return {k:v for k,v in event.items() if k!="type"}
    raise AppError("empty_response","No response was generated.",502)

@router.post("/chat/stream")
def stream(body: ChatRequest, request: Request, owner: str = Depends(workspace_owner)):
    service = request.app.state.chat
    prepared = service.prepare(owner,body)
    def lines():
        try:
            for event in service.events(owner,body,prepared):
                yield json.dumps(event,ensure_ascii=False)+"\n"
        except AppError as exc:
            yield json.dumps({"type":"error","code":exc.code,"message":exc.message,"status":exc.status})+"\n"
        except Exception:
            log.error("Unexpected streaming failure")
            yield json.dumps({"type":"error","code":"internal_error","message":"Unexpected server error.","status":500})+"\n"
    return StreamingResponse(lines(),media_type="application/x-ndjson",
                             headers={"Cache-Control":"no-store","X-Accel-Buffering":"no"})
