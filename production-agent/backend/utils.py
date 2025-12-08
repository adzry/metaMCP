"""
Utility functions for calling external LLM providers asynchronously.

This module centralises the logic for making HTTP requests to Z.AI,
OpenAI and Anthropic.  Calls are made in a thread pool via
``asyncio.to_thread`` so they do not block the event loop.  Additional
providers can be added by extending the ``call_llm`` dispatch function.
"""

import os
import requests
import asyncio

def _call_glm_4_6(prompt: str) -> str:
    api_key = os.getenv("ZAI_API_KEY")
    if not api_key:
        raise RuntimeError("ZAI_API_KEY not set in environment.")
    url = "https://api.z.ai/api/paas/v4/chat/completions"
    payload = {
        "model": "glm-4.6",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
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
    return data.get("choices", [{}])[0].get("message", {}).get("content", "")

def _call_openai_chatgpt(prompt: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set in environment.")
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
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
    return data.get("choices", [{}])[0].get("message", {}).get("content", "")

def _call_claude(prompt: str) -> str:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set in environment.")
    url = "https://api.anthropic.com/v1/messages"
    payload = {
        "model": "claude-3-sonnet-20240229",
        "messages": [
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 1024,
        "temperature": 0.7,
    }
    headers = {
        "Content-Type": "application/json",
        "X-API-Key": api_key,
        "Anthropic-Version": "2023-06-01",
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    # Response format differs for Claude
    parts = data.get("content", [])
    return parts[0].get("text", "") if parts else ""

def call_llm(model: str, prompt: str) -> str:
    """Synchronous dispatch for supported LLM providers."""
    if model == "glm-4.6":
        return _call_glm_4_6(prompt)
    if model == "chatgpt":
        return _call_openai_chatgpt(prompt)
    if model == "claude":
        return _call_claude(prompt)
    raise ValueError(f"Unknown model: {model}")

async def call_llm_async(model: str, prompt: str) -> str:
    """
    Asynchronously call the requested LLM.  The synchronous HTTP
    call is offloaded to a thread via ``asyncio.to_thread``.
    """
    return await asyncio.to_thread(call_llm, model, prompt)
