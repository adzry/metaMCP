"""
Entry point for the production agent backend.

This FastAPI application exposes:

* ``/api/chat`` – chat with an LLM, storing and retrieving conversation history.
* ``/api/memory/summarise`` – summarise a past conversation using an LLM.
* ``/api/memory/search`` – search conversation summaries for keywords.
* ``/api/files/*`` – list, read, search and summarise files in the local cloud storage.
* ``/api/langgraph/execute`` – run a simple LangGraph workflow definition.

All endpoints except ``/health`` require a valid bearer token when
``AUTH_TOKEN`` is set.
"""

import os
import asyncio
from typing import Optional, Literal, Any, Dict, List

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from auth import get_current_token
from memory import MemoryManager
from utils import call_llm_async

load_dotenv()

# Set up FastAPI
app = FastAPI(title="Production Agent Backend")

# CORS configuration – adjust origins as needed
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Memory manager instance
DB_PATH = os.getenv("DB_PATH", "./data/memory.db")
memory_manager = MemoryManager(DB_PATH)


class ChatRequest(BaseModel):
    conversation_id: Optional[str] = Field(
        None,
        description="Existing conversation ID.  Leave blank to start a new conversation.",
    )
    message: str
    model: Literal["glm-4.6", "chatgpt", "claude"] = Field(
        ..., description="Target LLM model"
    )


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str


class SummariseRequest(BaseModel):
    conversation_id: str
    model: Literal["glm-4.6", "chatgpt", "claude"]


class SummariseResponse(BaseModel):
    summary: str


class MemorySearchRequest(BaseModel):
    query: str


class MemorySearchResult(BaseModel):
    conversation_id: str
    summary: str


class LangGraphExecuteRequest(BaseModel):
    # For demonstration purposes, the workflow is simply a list of
    # instructions.  Each instruction is a dict with 'model' and
    # 'prompt'.  A real implementation would use LangGraph and
    # structured node definitions.
    workflow: List[Dict[str, Any]]


class LangGraphExecuteResponse(BaseModel):
    outputs: List[str]


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, _: str = Depends(get_current_token)) -> ChatResponse:
    # Create conversation if necessary
    conversation_id = req.conversation_id or memory_manager.new_conversation()
    # Append user message
    memory_manager.append_message(conversation_id, "user", req.message)
    # Call the LLM
    try:
        reply = await call_llm_async(req.model, req.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    # Append assistant message
    memory_manager.append_message(conversation_id, "assistant", reply)
    return ChatResponse(conversation_id=conversation_id, reply=reply)


@app.post("/api/memory/summarise", response_model=SummariseResponse)
async def summarise_memory(req: SummariseRequest, _: str = Depends(get_current_token)) -> SummariseResponse:
    try:
        summary = memory_manager.summarise_conversation(
            req.conversation_id,
            lambda p: asyncio.run(call_llm_async(req.model, p)),
        )
        return SummariseResponse(summary=summary)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/memory/search", response_model=List[MemorySearchResult])
async def search_memory(req: MemorySearchRequest, _: str = Depends(get_current_token)) -> List[MemorySearchResult]:
    results = memory_manager.search_memory(req.query)
    return [MemorySearchResult(conversation_id=c_id, summary=s) for c_id, s in results]


@app.post("/api/langgraph/execute", response_model=LangGraphExecuteResponse)
async def langgraph_execute(req: LangGraphExecuteRequest, _: str = Depends(get_current_token)) -> LangGraphExecuteResponse:
    """
    Execute a simple linear workflow.  Each step must contain a 'model'
    and 'prompt'.  The output of each step is appended to the list.  A
    real implementation would delegate to a LangGraph instance.
    """
    outputs: List[str] = []
    for step in req.workflow:
        model = step.get("model")
        prompt = step.get("prompt")
        if not model or not prompt:
            outputs.append("(invalid step)")
            continue
        try:
            result = await call_llm_async(model, prompt)
            outputs.append(result)
        except Exception as e:
            outputs.append(f"Error: {e}")
    return LangGraphExecuteResponse(outputs=outputs)


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
