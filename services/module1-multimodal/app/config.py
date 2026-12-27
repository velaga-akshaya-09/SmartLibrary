from common.settings import CommonSettings


class Module1Settings(CommonSettings):
    """Configuration for Module 1 Multimodal AI microservice."""

    service_name: str = "module1-multimodal"
    service_version: str = "1.0.0"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_fallback_models: str = "gemini-3.5-flash,gemini-3.1-flash-lite"

    max_audio_mb: int = 20
    max_video_mb: int = 50
    max_image_mb: int = 10

    request_timeout_seconds: int = 90
    max_retries: int = 2

    @property
    def fallback_models_list(self) -> list[str]:
        return [m.strip() for m in self.gemini_fallback_models.split(",") if m.strip()]


settings = Module1Settings()
