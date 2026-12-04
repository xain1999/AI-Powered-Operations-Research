"""Vendor-neutral access to chat-style language models (Chapter 2)."""
from .base import ChatResult, LLMClient, Message, system, user
from .log import logged_chat
from .ollama import OllamaClient
from .scripted import ScriptedClient
from .sdk import AnthropicClient, OpenAIClient

__all__ = [
           "AnthropicClient",
           "ChatResult",
           "LLMClient",
           "Message",
           "OllamaClient",
           "OpenAIClient",
           "ScriptedClient",
           "logged_chat",
           "system",
           "user",
]
