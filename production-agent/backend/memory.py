"""
Memory management for the production agent.

This module provides a simple conversation memory store backed by SQLite.
Each conversation is identified by a UUID and consists of a series of
messages (role/content pairs).  Summaries of long conversations can be
generated on demand via the provided summarisation helper.

Embeddings:  A placeholder implementation is provided.  To use a real
vector database, replace the `_embed` and `_similarity_search` methods
with calls into your chosen embedding model and vector store.

"""

import os
import uuid
import sqlite3
from typing import List, Tuple, Optional, Iterable

import numpy as np
from sentence_transformers import SentenceTransformer
import faiss

class MemoryManager:
    def __init__(self, db_path: str) -> None:
        self.db_path = os.path.abspath(db_path)
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

        # Set up embedding model and FAISS index.  These are lazy
        # initialised to avoid expensive startup if embeddings are not
        # used.  ``self.index`` holds the FAISS index and
        # ``self.embeddings`` caches the embeddings model.
        self.index: Optional[faiss.IndexFlatIP] = None
        self.embeddings_model: Optional[SentenceTransformer] = None

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                conversation_id TEXT,
                idx INTEGER,
                role TEXT,
                content TEXT,
                PRIMARY KEY (conversation_id, idx),
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS memory_vectors (
                conversation_id TEXT,
                vector BLOB,
                summary TEXT,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );
            """
        )
        conn.commit()
        conn.close()

    def _get_embeddings_model(self) -> SentenceTransformer:
        """Lazily load the sentence transformer model."""
        if self.embeddings_model is None:
            # Use a lightweight model to keep resource usage low.  You can
            # swap this out for any sentence-transformers model.
            self.embeddings_model = SentenceTransformer("all-MiniLM-L6-v2")
        return self.embeddings_model

    def _embed(self, texts: List[str]) -> np.ndarray:
        """Return an array of embeddings for the provided list of texts."""
        model = self._get_embeddings_model()
        embeddings = model.encode(texts, convert_to_numpy=True)
        # Normalise embeddings for cosine similarity (FAISS uses inner product)
        faiss.normalize_L2(embeddings)
        return embeddings

    def _get_faiss_index(self) -> faiss.IndexFlatIP:
        """Lazily create and return the FAISS index."""
        if self.index is None:
            # We use inner-product (cosine similarity) index; dimension will
            # be inferred on first addition.
            self.index = faiss.IndexFlatIP(384)  # dimension of MiniLM-L6-v2
        return self.index

    def new_conversation(self) -> str:
        """Create and return a new conversation ID."""
        conversation_id = str(uuid.uuid4())
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("INSERT INTO conversations (id) VALUES (?)", (conversation_id,))
        conn.commit()
        conn.close()
        return conversation_id

    def append_message(self, conversation_id: str, role: str, content: str) -> None:
        """Append a message to the conversation."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            "SELECT COALESCE(MAX(idx), -1) + 1 FROM messages WHERE conversation_id = ?",
            (conversation_id,),
        )
        next_idx = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO messages (conversation_id, idx, role, content) VALUES (?, ?, ?, ?)",
            (conversation_id, next_idx, role, content),
        )
        conn.commit()
        conn.close()

    def get_messages(self, conversation_id: str) -> List[Tuple[str, str]]:
        """Return all messages (role, content) in order for a conversation."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY idx ASC",
            (conversation_id,),
        )
        rows = cur.fetchall()
        conn.close()
        return [(role, content) for role, content in rows]

    def summarise_conversation(self, conversation_id: str, llm_callable) -> str:
        """
        Summarise a conversation using the provided LLM callable.

        The llm_callable must accept a single prompt string and return a
        summary.  A brief summary is stored in the memory_vectors table
        along with a dummy vector (placeholder for future embedding).
        """
        messages = self.get_messages(conversation_id)
        text = "\n".join([f"{role}: {content}" for role, content in messages])
        prompt = f"Summarise this conversation as bullet points:\n\n{text}"
        summary = llm_callable(prompt)
        # Generate and store an embedding for the summary
        embedding = self._embed([summary])[0]
        vector_bytes = embedding.tobytes()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            "INSERT OR REPLACE INTO memory_vectors (conversation_id, vector, summary) VALUES (?, ?, ?)",
            (conversation_id, vector_bytes, summary),
        )
        conn.commit()
        conn.close()
        # Also update the FAISS index.  We maintain an in-memory index to
        # avoid scanning all vectors on every search.  Each vector is
        # indexed by its conversation ID hashed to an integer.
        index = self._get_faiss_index()
        # If the index is empty, train it with the first vector
        # (IndexFlatIP doesn't need training but dimension must match).
        embedding_matrix = np.array([embedding]).astype('float32')
        index.add(embedding_matrix)
        return summary

    def search_memory(self, query: str) -> List[Tuple[str, str]]:
        """
        Perform a vector similarity search over stored conversation summaries.

        The query string is embedded and compared against all stored
        conversation embeddings using cosine similarity.  Returns the
        top 5 most similar summaries.  If no vector index is available,
        falls back to substring search.
        """
        # Try to embed the query
        try:
            query_vec = self._embed([query])[0]
        except Exception:
            query_vec = None

        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        # Fetch all vectors and summaries
        cur.execute("SELECT conversation_id, vector, summary FROM memory_vectors")
        rows = cur.fetchall()
        conn.close()

        # If no embeddings stored yet or embedding failed, fall back to substring search
        if not rows or query_vec is None:
            return [
                (conversation_id, summary)
                for conversation_id, _, summary in rows
                if query.lower() in summary.lower()
            ]

        # Build arrays of stored vectors and conversation IDs
        vectors = []
        ids: List[str] = []
        summaries: List[str] = []
        for conversation_id, vec_bytes, summary in rows:
            try:
                vec = np.frombuffer(vec_bytes, dtype='float32')
                if vec.size != 384:
                    continue
                vectors.append(vec)
                ids.append(conversation_id)
                summaries.append(summary)
            except Exception:
                continue
        if not vectors:
            return []
        vector_matrix = np.vstack(vectors).astype('float32')
        faiss.normalize_L2(vector_matrix)
        # Compute similarity
        query_mat = np.array([query_vec], dtype='float32')
        faiss.normalize_L2(query_mat)
        # Use FAISS for similarity search
        index = faiss.IndexFlatIP(vector_matrix.shape[1])
        index.add(vector_matrix)
        D, I = index.search(query_mat, min(5, len(vector_matrix)))
        results: List[Tuple[str, str]] = []
        for idx in I[0]:
            if 0 <= idx < len(ids):
                results.append((ids[idx], summaries[idx]))
        return results
