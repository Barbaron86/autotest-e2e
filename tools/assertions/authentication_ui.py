from http import HTTPStatus

import allure
from httpx import Response as ApiResponse
from loguru import logger
from playwright.sync_api import BrowserContext, Response

from clients.users.user_schema import CreateUserRequestSchema, CreateUserResponseSchema, GetUserResponseSchema
from pages.authentication.login_page import LoginPage
from pages.courses.courses_list_page import CoursesListPage
from tools.assertions.base import assert_equal, assert_status_code
from tools.assertions.errors import assert_browser_server_error
from tools.assertions.users import assert_create_user_response
from tools.logger import log_model
from tools.routes import AppRoute

authentication_logger = logger.bind(component="AUTH", diagnostic_safe=True)


def assert_browser_session_cookies(context: BrowserContext) -> None:
    """Проверяет, что браузер получил непустые access и refresh cookies."""
    with allure.step("Check browser received both session cookies"):
        authentication_logger.info("Check non-empty access and refresh cookies in the browser context")
        cookie_names = {cookie["name"] for cookie in context.cookies() if cookie["value"]}
        missing_cookies = {"access_token", "refresh_token"} - cookie_names
        assert_equal(missing_cookies, set(), name="missing or empty browser session cookies")


def assert_browser_registration_response(
    response: Response, expected: CreateUserRequestSchema
) -> CreateUserResponseSchema:
    """Проверяет статус регистрации и данные пользователя из браузерного ответа."""
    with allure.step("Check user registered through UI"):
        authentication_logger.info("Check browser registration and the new user profile")
        assert_status_code(response.status, HTTPStatus.OK)
        response_data = CreateUserResponseSchema.model_validate_json(response.body())
        assert_create_user_response(expected, response_data)
        return response_data


@allure.step("Check authenticated courses page")
def assert_authenticated_courses_page(page: CoursesListPage, expected: CreateUserRequestSchema) -> None:
    """Проверяет доступ к курсам и приветствие зарегистрированного пользователя."""
    authentication_logger.info("Check access to courses and the authenticated user's name")
    page.check_current_url(AppRoute.COURSES)
    page.navbar.check_visible(expected.first_name, expected.last_name)
    page.sidebar.check_visible()
    page.check_visible_empty_view()


@allure.step("Check logged-out user can sign in again")
def assert_login_form_ready(page: LoginPage) -> None:
    """Проверяет переход к форме входа после выхода из аккаунта."""
    authentication_logger.info("Check the login page after signing out")
    page.check_current_url(AppRoute.LOGIN)
    page.login_form.check_visible()
    page.login_button.check_visible()


def assert_browser_login_profile(
    login_response: Response, profile_response: Response, expected: CreateUserRequestSchema, user_id: str
) -> None:
    """Проверяет успешный повторный вход и UUID профиля браузерной сессии."""
    with allure.step("Check browser logged in to the registered account"):
        authentication_logger.info("Check browser login and the identity returned by /users/me")
        assert_status_code(login_response.status, HTTPStatus.NO_CONTENT)
        assert_equal(len(login_response.body()), 0, "login response body size")
        assert_status_code(profile_response.status, HTTPStatus.OK)
        response_data = GetUserResponseSchema.model_validate_json(profile_response.body())
        log_model("Browser current user", response_data)
        assert_equal(response_data.user.id, user_id, "authenticated user ID")
        assert_create_user_response(expected, CreateUserResponseSchema(user=response_data.user))


def assert_registered_user_persisted(response: ApiResponse, expected: CreateUserRequestSchema, user_id: str) -> None:
    """Сверяет зарегистрированный аккаунт через независимую API-сессию."""
    with allure.step("Check registered account through an independent API session"):
        authentication_logger.info("Check registration persisted the expected profile")
        assert_status_code(response.status_code, HTTPStatus.OK)
        response_data = GetUserResponseSchema.model_validate_json(response.content)
        log_model("Persisted registered user", response_data)
        assert_equal(response_data.user.id, user_id, "persisted user ID")
        assert_create_user_response(expected, CreateUserResponseSchema(user=response_data.user))


def assert_login_server_error(page: LoginPage, response: Response, expected_email: str, expected_detail: str) -> None:
    """Проверяет ошибку 500 и готовность повторить вход с сохранённым email."""
    with allure.step("Check login can be retried after the intercepted server error"):
        authentication_logger.info("Check HTTP 500 leaves the login form available for another attempt")
        assert_browser_server_error(response, expected_detail)
        page.check_current_url(AppRoute.LOGIN)
        page.error_alert.check_have_text(expected_detail)
        page.wrong_email_or_password_alert.check_hidden()
        page.session_expired_alert.check_hidden()
        page.pending_status.check_hidden()
        page.login_form.check_visible()
        page.login_form.email_input.check_have_value(expected_email)
        page.login_button.check_enabled()
