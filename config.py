from urllib.parse import urlsplit

from pydantic import Field, HttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки адресов стенда и таймаута HTTP-запросов."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ui_base_url: HttpUrl = HttpUrl("http://127.0.0.1:3000")
    api_base_url: HttpUrl = HttpUrl("http://127.0.0.1:8000")
    api_timeout: float = Field(default=100, gt=0, allow_inf_nan=False)

    @property
    def api_origin(self) -> str:
        """Возвращает Origin API без завершающего слеша для изменяющих запросов."""
        url = urlsplit(str(self.api_base_url))
        return f"{url.scheme}://{url.netloc}"

    @field_validator("api_base_url")
    @classmethod
    def validate_api_origin(cls, url: HttpUrl) -> HttpUrl:
        """Проверяет, что API_BASE_URL указывает на корень сервера.

        Адрес может содержать схему, хост, порт и завершающий `/`.
        Префикс `/api/v1` уже задан в `APIRoutes`.

        Args:
            url: Адрес API из настроек проекта.

        Returns:
            Проверенный адрес API.

        Raises:
            ValueError: Если адрес содержит дополнительный путь, учётные
                данные, параметры запроса или фрагмент.
        """
        has_extra_path = url.path not in (None, "/")
        has_credentials = url.username is not None or url.password is not None
        has_query_or_fragment = url.query is not None or url.fragment is not None

        if has_extra_path or has_credentials or has_query_or_fragment:
            raise ValueError("API_BASE_URL must be an origin such as http://127.0.0.1:8000")

        return url


settings = Settings()
