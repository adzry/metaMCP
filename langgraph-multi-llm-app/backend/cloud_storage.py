"""
cloud_storage.py
=================

This module provides simple file storage functionality for the
agentic system. Files are persisted to a local directory named
``cloud_storage`` in the repository root. The functions defined
here allow listing stored files, saving new files, reading
existing files, searching file contents for keywords, and
summarising file contents using the available language models.

By implementing storage locally, this module enables a
"personal cloud" that can grow and evolve with the user's data.
The summarisation capability leverages the existing LLM clients
exposed by the main server and can be extended to call any
supported model.
"""

import os
from typing import List, Dict, Tuple


STORAGE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cloud_storage")


def _ensure_storage_dir() -> None:
    """Ensure the storage directory exists."""
    os.makedirs(STORAGE_DIR, exist_ok=True)


def list_files() -> List[str]:
    """Return a list of filenames stored in the cloud storage directory."""
    _ensure_storage_dir()
    return [f for f in os.listdir(STORAGE_DIR) if os.path.isfile(os.path.join(STORAGE_DIR, f))]


def save_file(filename: str, content: str) -> None:
    """Save a file with the given filename and content to storage.

    If a file with the same name already exists it will be overwritten.
    """
    _ensure_storage_dir()
    filepath = os.path.join(STORAGE_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)


def read_file(filename: str) -> str:
    """Read and return the contents of the specified file.

    Raises FileNotFoundError if the file does not exist.
    """
    _ensure_storage_dir()
    filepath = os.path.join(STORAGE_DIR, filename)
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File '{filename}' not found")
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def search_files(keyword: str) -> List[Tuple[str, List[str]]]:
    """Search for a keyword in all stored files.

    Returns a list of tuples where each tuple contains the filename
    and a list of lines that contain the keyword. If no lines match
    in a file, the file is omitted from the result.
    """
    _ensure_storage_dir()
    results: List[Tuple[str, List[str]]] = []
    for filename in list_files():
        path = os.path.join(STORAGE_DIR, filename)
        try:
            with open(path, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f.readlines() if keyword.lower() in line.lower()]
            if lines:
                results.append((filename, lines))
        except Exception:
            # Skip unreadable files
            continue
    return results


async def summarise_file(filename: str, llm_callable) -> str:
    """Summarise the contents of a file using the provided LLM callable.

    :param filename: Name of the file to summarise.
    :param llm_callable: A function that accepts a single prompt string
        and returns a summary string. This can be bound to a specific
        LLM provider (e.g., GLM-4.6, ChatGPT, Claude).
    :returns: Summary string of the file content.
    """
    content = read_file(filename)
    prompt = f"Summarise the following document in a concise manner:\n\n{content}"
    # The llm_callable should be an async function or support awaiting.
    if callable(llm_callable):
        result = await llm_callable(prompt)
        return result
    raise ValueError("llm_callable must be a callable that returns a string summary")