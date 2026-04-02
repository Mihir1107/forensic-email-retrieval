from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    n8n_webhook_url: str = "http://n8n:5678/webhook/email-retrieval"
    n8n_webhook_secret: str = ""
    n8n_timeout_seconds: int = 120

    model_config = {"env_file": ".env"}


settings = Settings()
