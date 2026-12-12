from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    SQLITE_DB_PATH: str = "./data/portfolio.db"

    JWT_SECRET: str = "change-me"

    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "anthropic/claude-3.5-sonnet"
    OPENROUTER_CLASSIFIER_MODEL: str = "openai/gpt-4o-mini"
    OPENROUTER_TRANSLATOR_MODEL: str = "openai/gpt-4o-mini"
    GENERATION_TEMPERATURE: float = 0.3

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""

    JONATHAN_EMAIL: str = ""
    PABLO_EMAIL: str = ""

    CORS_ORIGINS: list[str] = ["http://localhost:4321"]

    CHAT_DAILY_LIMIT: int = 10
    EMAIL_DAILY_LIMIT: int = 2

    RETRIEVAL_GLOBAL_K_PER_PROFILE: int = 5
    RETRIEVAL_PERSONAL_K: int = 10
    RETRIEVAL_DEDUPE_THRESHOLD: float = 0.86
    # Zero disables filtering, including for negative scores, until calibrated on real queries.
    RETRIEVAL_MIN_SCORE: float = 0.0
    RETRIEVAL_HISTORY_MAX_WORDS: int = 6  # Zero disables history.
    RETRIEVAL_PROJECT_K: int = 3
    # Project docs join the context only if their best score >= best profile score * this ratio.
    RETRIEVAL_PROJECT_MIN_RATIO: float = 1.0

    LOG_FILE_PATH: str = "./logs/app.log"

    # LangSmith (observabilidad del agente; opcional)
    LANGSMITH_TRACING: bool = False
    LANGSMITH_API_KEY: str = ""
    LANGSMITH_PROJECT: str = "portfolio-agent"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    def validate_required(self) -> None:
        errors = []
        if self.JWT_SECRET == "change-me":
            errors.append("JWT_SECRET must be set to a secure random value")
        if not self.OPENROUTER_API_KEY:
            errors.append("OPENROUTER_API_KEY is required")
        if errors:
            raise ValueError(
                "Missing required configuration:\n" + "\n".join(f"  - {e}" for e in errors)
            )


settings = Settings()
