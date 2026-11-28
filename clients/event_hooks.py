import allure
from httpx import Request, Response
from loguru import logger

from tools.http.curl import make_curl_from_request

logger = logger.bind(component="HTTP", diagnostic_safe=True)


def curl_event_hook(request: Request) -> None:
    """Прикрепляет безопасный cURL к текущему шагу HTTP-запроса в Allure."""
    allure.attach(make_curl_from_request(request), name="cURL command", attachment_type=allure.attachment_type.TEXT)


def log_request_event_hook(request: Request) -> None:
    """Записывает метод и путь запроса без заголовков и тела."""
    logger.info(f"→ {request.method} {request.url.path}")


def log_response_event_hook(response: Response) -> None:
    """Записывает статус, метод и путь ответа без его тела."""
    logger.info(
        f"← {response.status_code} {response.reason_phrase} {response.request.method} {response.request.url.path}"
    )
