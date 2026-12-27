
"""Groq SDK transport and LangChain prompt orchestration."""

import logging
from dataclasses import dataclass
from typing import Iterator

from app.core.errors import AppError

logger = logging.getLogger(__name__)


@dataclass
class Delta:
    text: str = ""
    finish_reason: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class GroqProvider:

    def __init__(self, settings):
        self.settings = settings

    def stream(
        self,
        messages,
        *,
        temperature,
        max_tokens
    ) -> Iterator[Delta]:

        if not self.settings.provider_ready:
            raise AppError(
                "provider_not_configured",
                "Groq API key is missing from the backend.",
                503
            )

        from groq import (
            Groq,
            AuthenticationError,
            RateLimitError,
            APIConnectionError,
            APIStatusError
        )

        from langchain_core.prompts import (
            ChatPromptTemplate,
            MessagesPlaceholder
        )

        from langchain_core.messages import (
            HumanMessage,
            AIMessage
        )

        # Prompt template
        template = ChatPromptTemplate.from_messages([
            ("system", "{system}"),
            MessagesPlaceholder("history"),
            ("human", "{question}")
        ])

        # Conversation memory
        history = [
            HumanMessage(content=m["content"])
            if m["role"] == "user"
            else AIMessage(content=m["content"])
            for m in messages[1:-1]
        ]

        rendered = template.invoke({
            "system": messages[0]["content"],
            "history": history,
            "question": messages[-1]["content"]
        }).to_messages()

        role_map = {
            "system": "system",
            "human": "user",
            "ai": "assistant"
        }

        payload = [
            {
                "role": role_map[m.type],
                "content": m.content
            }
            for m in rendered
        ]

        try:

            with Groq(
                api_key=self.settings.groq_api_key.get_secret_value(),
                timeout=self.settings.llm_timeout_seconds,
                max_retries=1
            ) as client:

                # Standard Groq streaming configuration
                with client.chat.completions.create(
                    model=self.settings.groq_model,
                    messages=payload,
                    temperature=temperature,
                    max_completion_tokens=max_tokens,
                    stream=True
                ) as stream:

                    for chunk in stream:

                        choices = chunk.choices or []
                        choice = choices[0] if choices else None

                        usage = (
                            getattr(chunk, "usage", None)
                            or getattr(
                                getattr(chunk, "x_groq", None),
                                "usage",
                                None
                            )
                        )

                        yield Delta(
                            text=(choice.delta.content or "")
                            if choice else "",

                            finish_reason=choice.finish_reason
                            if choice else None,

                            prompt_tokens=getattr(
                                usage, "prompt_tokens", None
                            ),

                            completion_tokens=getattr(
                                usage, "completion_tokens", None
                            ),

                            total_tokens=getattr(
                                usage, "total_tokens", None
                            )
                        )

        except AuthenticationError:
            raise AppError(
                "provider_auth",
                "Groq rejected the backend API key.",
                502
            ) from None

        except RateLimitError:
            raise AppError(
                "rate_limited",
                "Groq quota exceeded. Wait and try again.",
                429
            ) from None

        except APIConnectionError:
            raise AppError(
                "provider_timeout",
                "Groq connection timed out. Try again.",
                504
            ) from None

        except APIStatusError as exc:

            logger.error(
                "Groq API failure: HTTP %s, code=%s",
                exc.status_code,
                getattr(exc, "code", None)
            )

            if exc.status_code in (400, 404):
                raise AppError(
                    "provider_model",
                    "Groq rejected the model or request parameters.",
                    502
                ) from None

            raise AppError(
                "provider_error",
                "Groq service is temporarily unavailable.",
                502
            ) from None
