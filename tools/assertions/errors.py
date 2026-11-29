from http import HTTPStatus
from typing import Any

import allure
from playwright.sync_api import Response as BrowserResponse

from clients.base_schema import BaseSchema
from clients.error_schema import InternalErrorResponseSchema, ValidationErrorResponseSchema, ValidationErrorSchema
from tools.assertions.base import assert_equal, assert_lens, assert_status_code
from tools.error_types import ValidationErrorType


class ValidationErrorExpectation(BaseSchema):
    """Ожидаемые признаки ошибки, отдельные от схемы фактического ответа.

    Context сравнивается, если явно передан, включая явный None.
    Message сравнивается только при заданном тексте бизнес-причины.
    """

    type: ValidationErrorType
    location: list[str | int]
    input: Any
    context: dict[str, Any] | None = None
    message: str | None = None


def assert_validation_error(actual: ValidationErrorSchema, expected: ValidationErrorExpectation) -> None:
    """Проверяет соответствие ошибки валидации ожидаемой.

    Args:
        actual: Фактическая ошибка валидации.
        expected: Ожидаемые признаки ошибки и при необходимости бизнес-причина.

    Raises:
        AssertionError: Если хотя бы один проверяемый признак ошибки не совпадает.
    """
    assert_equal(actual.type, expected.type, name="type")
    with allure.step("Check validation error input"):
        assert _values_match(actual.input, expected.input), "Incorrect value or type for validation error input."
    if "context" in expected.model_fields_set:
        with allure.step("Check validation error context"):
            assert _values_match(actual.context, expected.context), (
                "Incorrect value or type for validation error context."
            )
    if expected.message is not None:
        assert_equal(actual.message, expected.message, name="message")
    assert_equal(actual.location, expected.location, name="location")


def _values_match(actual: Any, expected: Any) -> bool:
    """Сравнивает вложенные коллекции и различает типы int, float и bool."""
    if type(expected) in (int, float, bool):
        return type(actual) is type(expected) and actual == expected
    if isinstance(expected, dict):
        return (
            isinstance(actual, dict)
            and actual.keys() == expected.keys()
            and all((_values_match(actual[key], value) for key, value in expected.items()))
        )
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(actual) == len(expected)
            and all(
                (
                    _values_match(actual_value, expected_value)
                    for actual_value, expected_value in zip(actual, expected, strict=True)
                )
            )
        )
    return bool(actual == expected)


def assert_validation_error_response(
    actual: ValidationErrorResponseSchema, expected: list[ValidationErrorExpectation]
) -> None:
    """Проверяет количество и содержимое ошибок валидации API.

    Args:
        actual: Фактический ответ API с ошибками валидации.
        expected: Ожидаемые ошибки в порядке их получения.

    Raises:
        AssertionError: Если количество, порядок или проверяемые признаки ошибок не совпадают.
    """
    assert_lens(actual.detail, expected, "details")
    for index, detail in enumerate(expected):
        assert_validation_error(actual=actual.detail[index], expected=detail)


def assert_internal_error_response(actual: InternalErrorResponseSchema, expected: InternalErrorResponseSchema) -> None:
    """Проверяет соответствие сообщения об ошибке API ожидаемому.

    Args:
        actual: Фактический ответ API с сообщением об ошибке.
        expected: Ожидаемый ответ с сообщением об ошибке.

    Raises:
        AssertionError: Если сообщения об ошибке не совпадают.
    """
    assert_equal(actual.detail, expected.detail, name="detail")


def assert_browser_server_error(response: BrowserResponse, expected_detail: str) -> None:
    """Проверяет статус и сообщение подменённой ошибки сервера из браузера."""
    with allure.step("Check the simulated HTTP 500 response"):
        assert_status_code(response.status, HTTPStatus.INTERNAL_SERVER_ERROR)
        response_data = InternalErrorResponseSchema.model_validate_json(response.body())
        assert_internal_error_response(response_data, InternalErrorResponseSchema(detail=expected_detail))


def assert_invalid_uuid_response(
    actual: ValidationErrorResponseSchema, invalid_id: str, location: list[str | int]
) -> None:
    """Проверяет ошибку валидации некорректного UUID.

    Args:
        actual: Фактический ответ API с ошибками валидации.
        invalid_id: Некорректный идентификатор из запроса.
        location: Ожидаемое расположение ошибочного параметра.

    Raises:
        AssertionError: Если количество, тип, входное значение
            или расположение ошибок не соответствуют ожиданиям.
    """
    expected = [ValidationErrorExpectation(type=ValidationErrorType.UUID_PARSING, input=invalid_id, location=location)]
    assert_validation_error_response(actual=actual, expected=expected)
