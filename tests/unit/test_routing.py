"""Изолированные проверки счётчика и операций сетевой подмены."""

from collections.abc import Callable
from contextlib import nullcontext
from http import HTTPStatus
from json import loads
from typing import cast
from unittest.mock import Mock

import pytest
from playwright.sync_api import APIResponse, Error, Page, Route

from tools.routing import ApiMock, JsonValue

pytestmark = pytest.mark.unit


@pytest.fixture
def mock_page() -> Mock:
    """Подставляет регистрацию маршрутов без запуска браузера."""
    return Mock(spec=Page)


@pytest.fixture
def api_mock(mock_page: Mock) -> ApiMock:
    """Создаёт механизм подмен для страницы текущего теста."""
    return ApiMock(cast(Page, mock_page))


def _handler(mock_page: Mock) -> Callable[[Route], None]:
    """Возвращает последний зарегистрированный обработчик."""
    return cast(Callable[[Route], None], mock_page.route.call_args.args[1])


def _route(method: str = "GET") -> Mock:
    """Создаёт маршрут с заданным методом запроса."""
    return Mock(spec=Route, request=Mock(method=method))


class TestApiMock:
    """Проверяет собственную логику обёртки без запуска Playwright."""

    @pytest.mark.parametrize("times", [1, 3, None], ids=["once", "three-times", "persistent"])
    def test_counts_only_matching_method(self, api_mock: ApiMock, mock_page: Mock, times: int | None) -> None:
        """Чужой метод сохраняет лимит, а исчерпанный обработчик пропускает запрос."""
        target = "/items"
        api_mock.fulfill(method="GET", target=target, status=503, times=times)
        handler = _handler(mock_page)
        other_method = _route("POST")
        handler(other_method)
        other_method.fallback.assert_called_once_with()
        other_method.fulfill.assert_not_called()
        for _ in range(times or 4):
            route = _route()
            handler(route)
            route.fulfill.assert_called_once()
        if times is None:
            mock_page.unroute.assert_not_called()
        else:
            mock_page.unroute.assert_called_once_with(target, handler)
            late_route = _route()
            handler(late_route)
            late_route.fallback.assert_called_once_with()
            late_route.fulfill.assert_not_called()

    def test_waits_for_matching_requests_before_unroute(self, api_mock: ApiMock, mock_page: Mock) -> None:
        """Снимает обработчик после завершения всех начатых подмен."""
        api_mock.fulfill(method="GET", target="/items", status=200, times=2)
        handler = _handler(mock_page)
        first, second = _route(), _route()

        def finish_second(**_options: object) -> None:
            """Проверяет снятие обработчика при вложенном выполнении."""
            handler(second)
            mock_page.unroute.assert_not_called()

        first.fulfill.side_effect = finish_second
        handler(first)
        second.fulfill.assert_called_once()
        mock_page.unroute.assert_called_once_with("/items", handler)

    def test_removes_only_selected_handler(self, api_mock: ApiMock, mock_page: Mock) -> None:
        """Досрочное удаление повторяемо и адресовано конкретной регистрации."""
        remove_first = api_mock.fulfill(method="GET", target="/items", status=403, times=None)
        first_handler = _handler(mock_page)
        api_mock.fulfill(method="GET", target="/items", status=404, times=None)
        second_handler = _handler(mock_page)
        remove_first()
        remove_first()
        mock_page.unroute.assert_called_once_with("/items", first_handler)
        late_route, active_route = _route(), _route()
        first_handler(late_route)
        late_route.fallback.assert_called_once_with()
        second_handler(active_route)
        assert active_route.fulfill.call_args.kwargs["status"] == 404

    @pytest.mark.parametrize("times", [0, -1], ids=["zero", "negative"])
    def test_rejects_nonpositive_limit(self, api_mock: ApiMock, mock_page: Mock, times: int) -> None:
        """Отклоняет неверный лимит до регистрации обработчика."""
        with pytest.raises(ValueError):
            api_mock.fulfill(method="GET", target="/items", status=500, times=times)
        mock_page.route.assert_not_called()

    @pytest.mark.parametrize("body", [{"title": "sample"}, [{"id": "one"}], None], ids=["object", "array", "empty"])
    def test_fulfills_json_or_empty_response(self, api_mock: ApiMock, mock_page: Mock, body: JsonValue) -> None:
        """Подмена поддерживает JSON и HTTP 204 без тела."""
        status = HTTPStatus.NO_CONTENT if body is None else HTTPStatus.OK
        api_mock.fulfill(method="GET", target="/items", status=status, body=body)
        route = _route()
        _handler(mock_page)(route)
        options = route.fulfill.call_args.kwargs
        assert options["status"] == status
        assert options.get("json") == body
        assert options.get("body") in (None, "", b"")

    @pytest.mark.parametrize("modified_data", [{"title": "changed"}, None], ids=["object", "null"])
    def test_modifies_json_and_headers(self, api_mock: ApiMock, mock_page: Mock, modified_data: JsonValue) -> None:
        """Сохраняет статус и применимые заголовки при изменении JSON."""
        response = Mock(
            spec=APIResponse,
            status=202,
            headers={
                "Content-Type": "application/problem+json",
                "Content-Length": "20",
                "ETag": '"old"',
                "X-ID": "one",
            },
        )
        response.json.return_value = {"title": "original"}
        transform = Mock(return_value=modified_data)
        api_mock.modify(method="GET", target="/items", transform=transform)
        route = _route()
        route.fetch.return_value = response
        _handler(mock_page)(route)
        route.fetch.assert_called_once()
        transform.assert_called_once_with({"title": "original"})
        options = route.fulfill.call_args.kwargs
        assert loads(options["body"]) == modified_data
        assert options["response"] is response
        headers = {key.lower(): value for key, value in options["headers"].items()}
        assert headers == {"content-type": "application/problem+json", "x-id": "one"}
        response.dispose.assert_called_once_with()

    def test_preserves_transform_error_when_cleanup_fails(self, api_mock: ApiMock, mock_page: Mock) -> None:
        """Ошибки закрытой страницы при очистке не скрывают исходную ошибку преобразования."""
        response = Mock(spec=APIResponse)
        response.dispose.side_effect = Error("Context is closed")
        route = _route()
        route.fetch.return_value = response
        route.abort.side_effect = Error("Page is closed")
        mock_page.unroute.side_effect = Error("Page is closed")
        api_mock.modify(method="GET", target="/items", transform=Mock(side_effect=ValueError("Invalid transformation")))
        with pytest.raises(ValueError, match="Invalid transformation"):
            _handler(mock_page)(route)
        route.abort.assert_called_once_with()
        response.dispose.assert_called_once_with()
        mock_page.unroute.assert_called_once()

    def test_disposes_response_when_fulfill_fails(self, api_mock: ApiMock, mock_page: Mock) -> None:
        """Освобождает полученный ответ при ошибке передачи тела браузеру."""
        response = Mock(spec=APIResponse, headers={})
        route = _route()
        route.fetch.return_value = response
        route.fulfill.side_effect = Error("Page is closed")
        api_mock.modify(method="GET", target="/items", transform=Mock(return_value={}))
        with pytest.raises(Error, match="Page is closed"):
            _handler(mock_page)(route)
        response.dispose.assert_called_once_with()

    @pytest.mark.parametrize("cleanup", ["dispose", "unroute"])
    def test_reports_cleanup_error_after_success(self, api_mock: ApiMock, mock_page: Mock, cleanup: str) -> None:
        """Показывает ошибку очистки после успешной передачи ответа браузеру."""
        response = Mock(spec=APIResponse, headers={})
        response.json.return_value = {}
        route = _route()
        route.fetch.return_value = response
        cleanup_call = response.dispose if cleanup == "dispose" else mock_page.unroute
        cleanup_call.side_effect = Error("Cleanup failed")
        api_mock.modify(method="GET", target="/items", transform=Mock(return_value={}))

        with pytest.raises(Error, match="Cleanup failed"):
            _handler(mock_page)(route)

        route.fulfill.assert_called_once()
        response.dispose.assert_called_once_with()
        mock_page.unroute.assert_called_once()

    @pytest.mark.parametrize("error_code", [None, "connectionrefused"], ids=["default", "specific"])
    def test_aborts_without_http_response(self, api_mock: ApiMock, mock_page: Mock, error_code: str | None) -> None:
        """Передаёт выбранный код нативному abort."""
        api_mock.abort(method="GET", target="/items", error_code=error_code)
        route = _route()
        _handler(mock_page)(route)
        route.abort.assert_called_once_with(error_code=error_code)
        route.fulfill.assert_not_called()

    def test_registration_log_has_route_and_limit(self, api_mock: ApiMock, monkeypatch: pytest.MonkeyPatch) -> None:
        """Заголовок шага сохраняет query с UUID тестового пользователя и лимит."""
        step = Mock(return_value=nullcontext())
        monkeypatch.setattr("tools.routing.ui_step", step)
        target = "/api/v1/courses?userId=5ea113ee-5911-4e31-b965-736205888d4c"

        api_mock.fulfill(method="GET", target=target, status=500, times=3)

        step.assert_called_once_with(f"Intercept GET {target}: respond with HTTP 500, times=3")
