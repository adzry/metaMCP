import os
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from langchain_core.messages import HumanMessage
from agent_graph import build_agent_graph, call_glm_4_6, call_openai_chatgpt, call_claude, call_llm
from cloud_storage import list_files as storage_list_files, save_file as storage_save_file, \
    read_file as storage_read_file, search_files as storage_search_files, summarise_file as storage_summarise_file

load_dotenv()

PORT = int(os.getenv("PORT", "8000"))

app = FastAPI(title="LangGraph Multi-LLM Agent Backend")

# Allow frontend on any origin (you can restrict later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----- Pydantic models -----

class ChatRequest(BaseModel):
    message: str
    model: Literal["glm-4.6", "chatgpt", "claude"]


class ChatResponse(BaseModel):
    reply: str


# ----- Build agent graph once at startup -----

graph = build_agent_graph()


# ----- Routes -----

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    """
    Run a single-turn agent call with the selected model.
    Frontend sends: { message: "...", model: "glm-4.6" | "chatgpt" | "claude" }
    """
    state = {
        "messages": [HumanMessage(content=req.message)],
        "model": req.model,
        # Initialize planner/tool fields to None; they will be set during graph execution
        "use_tool": None,
        "tool_query": None,
        "tool_result": None,
    }

    result = graph.invoke(state)

    # pick the last assistant message
    msgs = result["messages"]
    if not msgs:
        return ChatResponse(reply="No response from agent.")
    reply = msgs[-1].content
    return ChatResponse(reply=reply)


# ---- Cloud Storage API ----

class UploadRequest(BaseModel):
    filename: str
    content: str


class UploadResponse(BaseModel):
    message: str


class ListFilesResponse(BaseModel):
    files: list[str]


class ReadFileResponse(BaseModel):
    filename: str
    content: str


class SearchRequest(BaseModel):
    keyword: str


class SearchResult(BaseModel):
    filename: str
    lines: list[str]


class SearchResponse(BaseModel):
    results: list[SearchResult]


class SummariseRequest(BaseModel):
    filename: str
    model: Literal["glm-4.6", "chatgpt", "claude"]


class SummariseResponse(BaseModel):
    summary: str


@app.post("/api/files/upload", response_model=UploadResponse)
def upload_file(req: UploadRequest):
    """
    Upload a file to the cloud storage.  The provided content will be
    saved under the given filename.  If a file with the same name
    already exists it will be overwritten.
    """
    try:
        storage_save_file(req.filename, req.content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return UploadResponse(message=f"File '{req.filename}' saved successfully.")


@app.get("/api/files/list", response_model=ListFilesResponse)
def list_files():
    """
    List all files stored in the cloud storage directory.
    """
    files = storage_list_files()
    return ListFilesResponse(files=files)


@app.get("/api/files/read", response_model=ReadFileResponse)
def read_file(filename: str):
    """
    Read and return the contents of the specified file.  Raises
    HTTP 404 if the file does not exist.
    """
    try:
        content = storage_read_file(filename)
        return ReadFileResponse(filename=filename, content=content)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/files/search", response_model=SearchResponse)
def search_files(req: SearchRequest):
    """
    Search for a keyword in all stored files and return matching lines.
    Each result includes the filename and lines containing the keyword.
    """
    results_raw = storage_search_files(req.keyword)
    results = [SearchResult(filename=f, lines=lines) for f, lines in results_raw]
    return SearchResponse(results=results)


@app.post("/api/files/summarise", response_model=SummariseResponse)
async def summarise_file(req: SummariseRequest):
    """
    Summarise the contents of the specified file using the chosen model.
    Supported models: glm-4.6, chatgpt, claude.
    """
    # Map model selection to the appropriate callable
    # Use the unified LLM wrapper. Wrap call_llm in an async wrapper to satisfy the storage API.
    async def llm_callable(prompt: str) -> str:
        """
        Wrapper around call_llm that executes the synchronous LLM call in a
        background thread.  FastAPI supports awaiting synchronous functions
        via asyncio.to_thread, which runs the call on a separate worker.
        Using a thread here prevents blocking the event loop while the
        underlying HTTP request executes.

        :param prompt: The text prompt to send to the LLM.
        :returns: The model's response as plain text.
        :raises HTTPException: If the model name is invalid.
        """
        import asyncio
        try:
            # Run the synchronous call in a thread pool so the async event
            # loop remains responsive.  call_llm will raise ValueError on
            # unknown models, which we convert to HTTP 400 below.
            return await asyncio.to_thread(call_llm, req.model, prompt)
        except ValueError as ve:
            # Convert unknown model errors into an HTTP 400 response.
            raise HTTPException(status_code=400, detail=str(ve))
    try:
        summary = await storage_summarise_file(req.filename, llm_callable)
        return SummariseResponse(summary=summary)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="0.0.0.0", port=PORT, reload=True)