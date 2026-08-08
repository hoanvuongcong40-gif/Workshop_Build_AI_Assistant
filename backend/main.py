import os
import json

from fastapi import FastAPI
from fastapi.middleware.cors import (
    CORSMiddleware,
)
from fastapi.responses import (
    StreamingResponse,
    FileResponse,
)
from fastapi.staticfiles import (
    StaticFiles,
)
from pydantic import BaseModel

from ai_engine import (
    stream_ai_response,
)

from rag_engine import (
    ingest_default_documents,
)


BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

PROJECT_DIR = os.path.dirname(
    BASE_DIR
)


FRONTEND_DIR = os.path.join(
    PROJECT_DIR,
    "frontend"
)

WIDGET_DIR = os.path.join(
    PROJECT_DIR,
    "embed-widget"
)


app = FastAPI(
    title="Groq AI Assistant",
    version="1.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.mount(
    "/frontend",
    StaticFiles(
        directory=FRONTEND_DIR
    ),
    name="frontend",
)


app.mount(
    "/embed-widget",
    StaticFiles(
        directory=WIDGET_DIR
    ),
    name="widget",
)


class PageContext(BaseModel):
    url: str | None = None
    title: str | None = None


class ChatRequest(BaseModel):
    message: str
    page_context: PageContext | None = None


@app.on_event("startup")
def startup_event():
    print(
        "Đang khởi động Groq AI Assistant..."
    )

    try:
        ingest_default_documents()

    except Exception as e:
        print(
            "Lỗi khởi tạo RAG:",
            e,
        )


@app.get("/")
def home():
    return FileResponse(
        os.path.join(
            FRONTEND_DIR,
            "index.html"
        )
    )


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "assistant": "Groq AI Assistant",
    }


@app.post("/api/chat")
async def chat(
    request: ChatRequest
):
    message = request.message.strip()

    if not message:
        return {
            "error":
                "Message không được để trống."
        }

    page_context = None

    if request.page_context:
        page_context = (
            request
            .page_context
            .model_dump()
        )

    def event_stream():
        try:
            for text in (
                stream_ai_response(
                    message,
                    page_context,
                )
            ):
                data = {
                    "type":
                        "text_delta",
                    "content":
                        text,
                }

                yield (
                    "data: "
                    + json.dumps(
                        data,
                        ensure_ascii=False,
                    )
                    + "\n\n"
                )

        except Exception as e:
            data = {
                "type":
                    "error",
                "content":
                    str(e),
            }

            yield (
                "data: "
                + json.dumps(
                    data,
                    ensure_ascii=False,
                )
                + "\n\n"
            )

        yield (
            "data: [DONE]\n\n"
        )

    return StreamingResponse(
        event_stream(),
        media_type=
            "text/event-stream",
        headers={
            "Cache-Control":
                "no-cache",
            "Connection":
                "keep-alive",
        },
    )