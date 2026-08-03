import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables and .env."""

    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-5.6-terra")
    deepseek_api_key: str = os.getenv("DEEPSEEK_API_KEY", "")
    deepseek_base_url: str = os.getenv(
        "DEEPSEEK_BASE_URL", "https://api.deepseek.com"
    )
    deepseek_model: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    knowledge_base_path: str = os.getenv("KNOWLEDGE_BASE_PATH", "data/knowledge")
    vector_store_path: str = os.getenv(
        "VECTOR_STORE_PATH", "data/vector_store"
    )
    katago_executable: str = os.getenv("KATAGO_EXECUTABLE", "")
    katago_model: str = os.getenv("KATAGO_MODEL", "")
    katago_config: str = os.getenv("KATAGO_CONFIG", "")
    katago_max_visits: int = int(os.getenv("KATAGO_MAX_VISITS", "100"))
    katago_timeout_seconds: float = float(
        os.getenv("KATAGO_TIMEOUT_SECONDS", "300")
    )

    @property
    def katago_configured(self) -> bool:
        return bool(
            self.katago_executable and self.katago_model and self.katago_config
        )


settings = Settings()
