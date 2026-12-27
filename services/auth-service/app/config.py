from common.settings import CommonSettings


class AuthSettings(CommonSettings):
    service_name: str = "auth-service"
    service_version: str = "1.0.0"


settings = AuthSettings()
