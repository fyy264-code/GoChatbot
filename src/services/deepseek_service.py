from collections.abc import Sequence

from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)

from src.services.openai_service import ChatMessage, GO_TEACHER_INSTRUCTIONS
from src.services.service_errors import DeepSeekServiceError


class DeepSeekGoTeacher:
    """DeepSeek client using the OpenAI-compatible Chat Completions API."""

    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        if not api_key or api_key == "your_deepseek_api_key_here":
            raise DeepSeekServiceError(
                "未找到 DeepSeek API Key。请在项目根目录的 .env 文件中设置 "
                "DEEPSEEK_API_KEY。"
            )

        self._client = OpenAI(api_key=api_key, base_url=base_url)
        self._model = model

    def reply(
        self,
        messages: Sequence[ChatMessage],
        knowledge_context: Sequence[str] | None = None,
    ) -> str:
        instructions = GO_TEACHER_INSTRUCTIONS
        if knowledge_context:
            context = "\n\n---\n\n".join(knowledge_context)
            instructions += (
                "\n\n回答用户问题时，优先参考下面的本地围棋知识库资料。"
                "资料不足时可以使用你的围棋知识补充，但不要编造资料中不存在的内容。"
                "无需逐字复述资料；如有帮助，可在回答末尾简要注明资料来源。\n\n"
                f"【本地知识库检索结果】\n{context}"
            )
        chat_messages = [
            {"role": "system", "content": instructions},
            *[
                {"role": message["role"], "content": message["content"]}
                for message in messages
                if message["role"] in {"user", "assistant"}
            ],
        ]

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=chat_messages,
            )
        except AuthenticationError as exc:
            raise DeepSeekServiceError(
                "DeepSeek API Key 无效或没有访问权限，请检查 .env 配置。"
            ) from exc
        except RateLimitError as exc:
            raise DeepSeekServiceError(
                "DeepSeek API 当前请求过多或额度不足，请稍后重试并检查账户额度。"
            ) from exc
        except APIConnectionError as exc:
            raise DeepSeekServiceError(
                "暂时无法连接 DeepSeek API，请检查网络连接和 base_url 配置后重试。"
            ) from exc
        except APIStatusError as exc:
            raise DeepSeekServiceError(
                f"DeepSeek API 返回错误（状态码 {exc.status_code}），请稍后重试。"
            ) from exc
        except Exception as exc:
            raise DeepSeekServiceError(
                "AI 服务发生未知错误，请稍后重试。"
            ) from exc

        answer = response.choices[0].message.content
        if not answer or not answer.strip():
            raise DeepSeekServiceError(
                "AI 服务未返回有效内容，请重新提问。"
            )
        return answer.strip()
