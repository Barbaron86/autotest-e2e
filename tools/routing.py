from collections.abc import Callable
from contextlib import suppress
from json import dumps
from re import Pattern
from typing import cast

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, Route

from tools.ui_steps import ui_step

type RouteTarget = str | Pattern[str] | Callable[[str], bool]
type JsonValue = str | int | float | bool | None | list[JsonValue] | dict[str, JsonValue]

_INVALIDATED_RESPONSE_HEADERS = frozenset(
    {
        "content-length",
        "content-encoding",
        "content-range",
        "transfer-encoding",
        "etag",
        "last-modified",
        "content-md5",
        "digest",
        "content-digest",
        "repr-digest",
    }
)


class ApiMock:
    """Регистрирует сетевые подмены на одной странице Playwright.

    URL сопоставляет Playwright. Можно передать путь относительно base_url
    вместе с query, полный URL, glob, регулярное выражение или предикат.
    Шаг регистрации показывает заданный тестом маршрут целиком.
    По умолчанию подмена срабатывает один раз. При times=None она действует
    до вызова возвращённой функции удаления или до закрытия страницы.
    """

    def __init__(self, page: Page) -> None:
        """Привязывает подмены к странице текущего теста."""
        self._page = page

    def fulfill(
        self,
        *,
        method: str,
        target: RouteTarget,
        status: int,
        body: JsonValue = None,
        times: int | None = 1,
    ) -> Callable[[], None]:
        """Возвращает заданный ответ вместо обращения к серверу.

        Args:
            method: HTTP-метод запроса.
            target: URL или поддерживаемый Playwright шаблон.
            status: HTTP-статус подмены.
            body: JSON-данные. При None ответ передаётся без тела.
            times: Лимит совпадений по URL и методу. None снимает лимит.

        Returns:
            Функция досрочного удаления этой подмены.
        """

        def respond(route: Route) -> None:
            """Передаёт статус и необязательное JSON-тело Playwright."""
            content_type = "application/json" if body is not None else None
            route.fulfill(status=status, json=body, content_type=content_type)

        return self._register(method, target, times, respond, f"respond with HTTP {status}")

    def modify(
        self,
        *,
        method: str,
        target: RouteTarget,
        transform: Callable[[JsonValue], JsonValue],
        times: int | None = 1,
    ) -> Callable[[], None]:
        """Изменяет JSON одного ответа сервера, сохраняя статус и применимые заголовки.

        Args:
            method: HTTP-метод запроса.
            target: URL или поддерживаемый Playwright шаблон.
            transform: Функция преобразования разобранного JSON в новый JSON.
            times: Лимит совпадений по URL и методу. None снимает лимит.

        Returns:
            Функция досрочного удаления этой подмены.
        """

        def respond(route: Route) -> None:
            """Получает ответ один раз и отправляет изменённое тело браузеру."""
            response = None
            try:
                response = route.fetch(max_redirects=0)
                original_data = cast(JsonValue, response.json())
                modified_data = transform(original_data)
                body = dumps(modified_data, ensure_ascii=False, allow_nan=False)

                headers = {name.lower(): value for name, value in response.headers.items()}
                for name in _INVALIDATED_RESPONSE_HEADERS:
                    headers.pop(name, None)
                headers.setdefault("content-type", "application/json")

                route.fulfill(response=response, headers=headers, body=body)
            except Exception:
                with suppress(PlaywrightError):
                    route.abort()
                if response is not None:
                    with suppress(PlaywrightError):
                        response.dispose()
                raise
            else:
                response.dispose()

        return self._register(method, target, times, respond, "modify JSON response")

    def abort(
        self,
        *,
        method: str,
        target: RouteTarget,
        times: int | None = 1,
        error_code: str | None = None,
    ) -> Callable[[], None]:
        """Имитирует сетевой сбой без HTTP-ответа.

        Args:
            method: HTTP-метод запроса.
            target: URL или поддерживаемый Playwright шаблон.
            times: Лимит совпадений по URL и методу. None снимает лимит.
            error_code: Код ошибки Playwright. При None используется failed.

        Returns:
            Функция досрочного удаления этой подмены.
        """

        def abort_request(route: Route) -> None:
            """Прерывает запрос через Playwright."""
            route.abort(error_code=error_code)

        return self._register(method, target, times, abort_request, "abort request")

    def _register(
        self,
        method: str,
        target: RouteTarget,
        times: int | None,
        action: Callable[[Route], None],
        description: str,
    ) -> Callable[[], None]:
        """Регистрирует обработчик с лимитом совпадений по методу."""
        if times is not None and times < 1:
            raise ValueError("times must be a positive integer or None")
        method = method.upper()
        remaining = times
        in_flight = 0

        def remove() -> None:
            """Перестаёт принимать совпадения и снимает завершившуюся подмену."""
            nonlocal remaining
            if remaining != 0:
                remaining = 0
                if in_flight == 0:
                    self._page.unroute(target, handle)

        def handle(route: Route) -> None:
            """Пропускает чужие методы и резервирует совпадение до сетевого вызова."""
            nonlocal remaining, in_flight
            if remaining == 0 or route.request.method != method:
                route.fallback()
                return
            if remaining is not None:
                remaining -= 1
            in_flight += 1
            succeeded = False
            try:
                action(route)
                succeeded = True
            finally:
                in_flight -= 1
                if remaining == 0 and in_flight == 0:
                    try:
                        self._page.unroute(target, handle)
                    except PlaywrightError:
                        if succeeded:
                            raise

        with ui_step(f"Intercept {method} {target}: {description}, times={times}"):
            self._page.route(target, handle)
        return remove
