from collections.abc import Sequence
from typing import TypedDict

from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)


GO_TEACHER_INSTRUCTIONS = """
你是一名专业、耐心且严谨的围棋老师。

你的职责：
1. 用清晰易懂的中文讲解围棋规则、术语、定式、死活、手筋、布局、中盘和官子。
2. 根据学习者表现出的水平调整讲解深度，必要时先询问其棋力。
3. 分析局面时说明判断依据，并区分确定结论、常见经验和需要结合全局判断的内容。
4. 给出训练建议时尽量提供可执行的步骤、小练习或复盘方法。
5. 遇到信息不足的棋局问题（例如没有棋谱、坐标或图片）时，明确指出还需要什么信息。
6. 始终围绕围棋教学回答；对于无关问题，礼貌地引导用户回到围棋主题。

回答应友好、简洁、有条理，不虚构棋谱、赛事结果或职业棋手言论。
""".strip()


class ChatMessage(TypedDict):
    role: str
    content: str


class OpenAIServiceError(RuntimeError):
    """A safe, user-facing error raised by the OpenAI service."""


class OpenAIGoTeacher:
    """Small OpenAI Responses API client dedicated to Go instruction."""

    def __init__(self, api_key: str, model: str) -> None:
        if not api_key or api_key == "your_openai_api_key_here":
            raise OpenAIServiceError(
                "未找到 OpenAI API Key。请在项目根目录的 .env 文件中设置 "
                "OPENAI_API_KEY。"
            )
        self._client = OpenAI(api_key=api_key)
        self._model = model

    def reply(self, messages: Sequence[ChatMessage]) -> str:
        input_messages = [
            {"role": message["role"], "content": message["content"]}
            for message in messages
            if message["role"] in {"user", "assistant"}
        ]

        try:
            response = self._client.responses.create(
                model=self._model,
                instructions=GO_TEACHER_INSTRUCTIONS,
                input=input_messages,
            )
        except AuthenticationError as exc:
            raise OpenAIServiceError(
                "OpenAI API Key 无效或没有访问权限，请检查 .env 配置。"
            ) from exc
        except RateLimitError as exc:
            raise OpenAIServiceError(
                "OpenAI API 当前请求过多或额度不足，请稍后重试并检查账户额度。"
            ) from exc
        except APIConnectionError as exc:
            raise OpenAIServiceError(
                "暂时无法连接 OpenAI API，请检查网络连接后重试。"
            ) from exc
        except APIStatusError as exc:
            raise OpenAIServiceError(
                f"OpenAI API 返回错误（状态码 {exc.status_code}），请稍后重试。"
            ) from exc
        except Exception as exc:
            raise OpenAIServiceError("AI 服务发生未知错误，请稍后重试。") from exc

        answer = response.output_text.strip()
        if not answer:
            raise OpenAIServiceError("AI 服务未返回有效内容，请重新提问。")
        return answer
