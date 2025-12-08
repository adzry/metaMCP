import os
from typing import Literal, TypedDict, List

import requests
from dotenv import load_dotenv

from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END

load_dotenv()

# ----- State definition -----

class AgentState(TypedDict):
    """
    State passed through the LangGraph.  It carries the chat
    messages, the selected model, and optional fields used by the
    planner and tool nodes.
    
    Attributes:
        messages: The conversation history.  On entry this will
            contain a single HumanMessage with the user's question.
        model: Which LLM provider to call (glm-4.6, chatgpt or claude).
        use_tool: Optional flag set by the planner to signal whether a
            tool is needed (e.g. a search).
        tool_query: The query extracted from the user message when
            invoking the tool.  Present only when use_tool is True.
        tool_result: The output of the tool.  Present only when a
            tool has been invoked.
    """
    messages: List[BaseMessage]
    model: Literal["glm-4.6", "chatgpt", "claude"]
    use_tool: bool | None
    tool_query: str | None
    tool_result: str | None


# ----- LLM helpers -----

def call_glm_4_6(prompt: str) -> str:
    """Call Z.AI GLM-4.6 chat completion API."""
    api_key = os.getenv("ZAI_API_KEY")
    if not api_key:
        raise RuntimeError("ZAI_API_KEY not set in environment.")

    url = "https://api.z.ai/api/paas/v4/chat/completions"
    payload = {
        "model": "glm-4.6",
        "messages": [
            {"role": "system", "content": "You are a helpful AI assistant."},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 1024,
        "temperature": 0.7,
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    resp = requests.post(url, json=payload, headers=headers, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise RuntimeError(f"Unexpected GLM-4.6 API response: {data}")


def call_openai_chatgpt(prompt: str) -> str:
    """Call OpenAI ChatGPT via LangChain wrapper."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set in environment.")

    llm = ChatOpenAI(
        model="gpt-4o-mini",  # or gpt-4.1, gpt-4o, etc.
        temperature=0.7,
    )
    resp = llm.invoke([HumanMessage(content=prompt)])
    return resp.content


def call_claude(prompt: str) -> str:
    """Call Anthropic Claude via LangChain wrapper."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set in environment.")

    llm = ChatAnthropic(
        model="claude-3-5-sonnet-20241022",  # adjust to your preferred Claude model
        temperature=0.7,
    )
    resp = llm.invoke([HumanMessage(content=prompt)])
    return resp.content


# Unified LLM wrapper
def call_llm(model: str, prompt: str) -> str:
    """
    Call the appropriate LLM based on the model identifier.

    This helper centralises the selection logic for GLM-4.6, ChatGPT and
    Claude, reducing repetition in other modules.

    :param model: One of "glm-4.6", "chatgpt" or "claude".
    :param prompt: The text prompt to send to the model.
    :returns: The assistant's response as plain text.
    :raises ValueError: If an unknown model is supplied.
    """
    if model == "glm-4.6":
        return call_glm_4_6(prompt)
    if model == "chatgpt":
        return call_openai_chatgpt(prompt)
    if model == "claude":
        return call_claude(prompt)
    raise ValueError(f"Unknown model: {model}")


# ----- Tool helper -----

def dummy_search(query: str) -> str:
    """
    Dummy search tool.  In a real system this would perform a web
    search or call an external API.  Here it simply returns a
    placeholder string so that the example can run offline.
    """
    # You can replace this with real search code or API calls.
    return f"[Tool] Search result for '{query}'."


# ----- LangGraph node -----

# Planner node: decide whether to use a tool based on user input.
def planner_node(state: AgentState) -> AgentState:
    """
    Inspect the last user message and determine if a tool should be
    invoked.  If the message starts with "search:", the planner
    extracts the query and sets the `use_tool` flag and `tool_query`.
    Otherwise it leaves them unset (None).
    """
    messages = state["messages"]
    last_msg = messages[-1]
    if not isinstance(last_msg, HumanMessage):
        # Should not happen but guard just in case
        state["use_tool"] = False
        return state
    content = last_msg.content.strip()
    # Check for a "search:" prefix (case-insensitive)
    if content.lower().startswith("search:"):
        query = content.split(":", 1)[1].strip()
        state["use_tool"] = True
        state["tool_query"] = query
    else:
        state["use_tool"] = False
    return state

# Tool node: perform a dummy search and append result to messages.
def tool_node(state: AgentState) -> AgentState:
    """
    If `use_tool` is True, perform a dummy search using the query
    extracted by the planner and append the result as a new user
    message.  The result is also stored in `tool_result` for
    inspection.  If no tool is needed, this node does nothing.
    """
    if state.get("use_tool"):
        query = state.get("tool_query") or ""
        result = dummy_search(query)
        state["tool_result"] = result
        # Append the tool result as a HumanMessage so the LLM can see it
        state["messages"] = state["messages"] + [HumanMessage(content=result)]
    return state

# LLM node: call the selected model with the accumulated messages.
def llm_node(state: AgentState) -> AgentState:
    """
    Route to the appropriate LLM based on `model` and append the
    assistant's response to the message list.
    """
    messages = state["messages"]
    if not messages:
        return state
    user_msg = messages[-1]  # last message assumed to be user or tool
    assert isinstance(user_msg, HumanMessage)

    # Delegate to the unified LLM wrapper rather than branching on the
    # model here.  Centralising model selection in call_llm makes it
    # easier to add new providers and ensures consistent behaviour.
    try:
        answer = call_llm(state["model"], user_msg.content)
    except ValueError as ve:
        # Attach error message into conversation so that the system
        # continues gracefully instead of raising an exception.
        answer = f"[Error] {str(ve)}"
    # Append assistant reply to the message history.
    new_messages = messages + [AIMessage(content=answer)]
    state["messages"] = new_messages
    return state


# ----- Build the graph -----

def build_agent_graph():
    """
    Build a simple LangGraph that supports a planner, an optional tool
    invocation, and an LLM call.  The flow is:
      1. planner_node determines if a tool should be used.
      2. tool_node executes the tool (dummy search) if needed.
      3. llm_node calls the selected LLM with the accumulated messages.

    The graph always runs through tool_node, but tool_node is a no-op
    when `use_tool` is False.
    """
    graph = StateGraph(AgentState)

    graph.add_node("planner_node", planner_node)
    graph.add_node("tool_node", tool_node)
    graph.add_node("llm_node", llm_node)

    # Start at the planner
    graph.set_entry_point("planner_node")
    # Always proceed to the tool node (tool is a no-op if not used)
    graph.add_edge("planner_node", "tool_node")
    # After tool, call the LLM
    graph.add_edge("tool_node", "llm_node")
    # End after the LLM response
    graph.add_edge("llm_node", END)

    return graph.compile()