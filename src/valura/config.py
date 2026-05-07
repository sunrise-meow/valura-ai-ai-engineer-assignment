from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Assignment setting: hard-pin classifier model to one Gemini id only.
_ALLOWED_GEMINI_MODELS = frozenset({"gemini-2.5-flash"})


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    gemini_api_key: str = ""
    gemini_model: str = Field(
        default="gemini-2.5-flash",
        description="Gemini model id for intent classification (see Google AI Studio).",
    )
    classifier_max_tokens: int = 600
    gemini_retry_attempts: int = 1
    pipeline_timeout_seconds: float = 25.0

    @field_validator("gemini_model")
    @classmethod
    def allowlisted_gemini_models(cls, v: str) -> str:
        if v not in _ALLOWED_GEMINI_MODELS:
            raise ValueError(
                "GEMINI_MODEL must be exactly 'gemini-2.5-flash'. "
                f"Got {v!r}."
            )
        return v

    @field_validator("gemini_retry_attempts")
    @classmethod
    def validate_retry_attempts(cls, v: int) -> int:
        if v < 1:
            raise ValueError("GEMINI_RETRY_ATTEMPTS must be >= 1.")
        return v


def get_settings() -> Settings:
    return Settings()
