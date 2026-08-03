from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Protocol

import streamlit as st

from src.config import settings

if TYPE_CHECKING:
    from src.services.deepseek_service import DeepSeekGoTeacher
    from src.services.openai_service import ChatMessage


class ChatService(Protocol):
    """Interface for a multi-turn chat service."""

    def ask(self, messages: Sequence[ChatMessage]) -> str:
        """Return an answer using the conversation history."""


class DeepSeekChatService:
    """Go teaching chat service backed by DeepSeek."""

    def __init__(self, teacher: DeepSeekGoTeacher, knowledge_base: object) -> None:
        self._teacher = teacher
        self._knowledge_base = knowledge_base

    def ask(self, messages: Sequence[ChatMessage]) -> str:
        question = next(
            (
                message["content"]
                for message in reversed(messages)
                if message["role"] == "user"
            ),
            "",
        )
        knowledge_context = self._knowledge_base.search(question, limit=3)
        return self._teacher.reply(messages, knowledge_context=knowledge_context)


@st.cache_resource(show_spinner=False)
def get_deepseek_teacher() -> DeepSeekGoTeacher:
    """Create one reusable OpenAI-compatible DeepSeek client per process."""

    from src.services.deepseek_service import DeepSeekGoTeacher

    return DeepSeekGoTeacher(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            model=settings.deepseek_model,
        )


@st.cache_resource(show_spinner=False)
def get_knowledge_base() -> object:
    """Load the persistent FAISS knowledge base once and reuse it."""

    # Keep heavyweight FAISS/PDF imports off the initial page-render path.
    from src.services.knowledge_base import EmptyKnowledgeBase, LocalGoKnowledgeBase

    try:
        return LocalGoKnowledgeBase(
                knowledge_dir=settings.knowledge_base_path,
                persist_dir=settings.vector_store_path,
            )
    except Exception:
        # A damaged/unsupported document must not disable the existing chat.
        return EmptyKnowledgeBase()


@st.cache_resource(show_spinner=False)
def get_chat_service() -> ChatService:
    """Return a cached chat service composed from cached resources."""

    return DeepSeekChatService(get_deepseek_teacher(), get_knowledge_base())


def clear_cached_chat_resources() -> None:
    """Invalidate chat resources after the knowledge index is rebuilt."""

    get_chat_service.clear()
    get_knowledge_base.clear()
