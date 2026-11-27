from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.db import SessionLocal
from app.deps import CurrentUser, get_current_user
from app.realtime import broker, format_sse
from app.services.stage import get_stage_state

router = APIRouter(prefix="/events", tags=["events"])


@router.get("/stream")
async def stream(
    request: Request,
    _user: CurrentUser = Depends(get_current_user),
) -> StreamingResponse:
    async def generate():
        async with SessionLocal() as session:
            state = await get_stage_state(session)
        state.version = broker.version
        yield "retry: 3000\n\n"
        yield format_sse(
            "stage.snapshot",
            state.model_dump(),
            event_id=state.version or None,
        )
        async for message in broker.subscribe():
            if await request.is_disconnected():
                break
            yield message

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )