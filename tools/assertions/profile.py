from http import HTTPStatus

import allure
from httpx import Response
from playwright.sync_api import Response as BrowserResponse

from clients.users.user_schema import GetUserResponseSchema, UserSchema
from pages.profile.profile_page import ProfilePage
from tools.assertions.base import assert_status_code
from tools.assertions.errors import assert_browser_server_error
from tools.assertions.users import assert_user
from tools.logger import log_model


@allure.step("Check displayed profile and navbar")
def assert_profile_displayed(page: ProfilePage, expected_user: UserSchema) -> None:
    """Сверяет поля формы и приветствие с данными тестового пользователя."""
    log_model("Expected displayed profile", expected_user)
    page.load_error_alert.check_hidden()
    page.retry_button.check_hidden()
    page.profile_form.check_values(
        first_name=expected_user.first_name,
        last_name=expected_user.last_name,
        middle_name=expected_user.middle_name,
        email=expected_user.email,
    )
    page.navbar.check_visible(first_name=expected_user.first_name, last_name=expected_user.last_name)


@allure.step("Check profile save in the browser")
def assert_profile_saved(page: ProfilePage, expected_user: UserSchema) -> None:
    """Ожидает успешное сохранение и сверяет обновлённое имя."""
    page.profile_form.saved_alert.check_have_text("Profile saved.")
    page.profile_form.error_alert.check_hidden()
    assert_profile_displayed(page, expected_user)


@allure.step("Check the persisted profile through GET /users/me")
def assert_profile_persisted(response: Response, expected_user: UserSchema) -> None:
    """Сверяет UUID и поля профиля, полученные независимым API-запросом."""
    assert_status_code(response.status_code, HTTPStatus.OK)
    get_user_me_response_data = GetUserResponseSchema.model_validate_json(response.content)
    assert_user(actual=get_user_me_response_data.user, expected=expected_user)


@allure.step("Check authenticated session before opening the profile")
def assert_profile_navigation_ready(page: ProfilePage, expected_user: UserSchema) -> None:
    """Ожидает завершения восстановления сессии и доступную ссылку профиля."""
    log_model("Expected authenticated user", expected_user)
    page.navbar.check_visible(first_name=expected_user.first_name, last_name=expected_user.last_name)
    page.sidebar.check_visible()


def assert_profile_load_failed(page: ProfilePage, response: BrowserResponse, expected_detail: str) -> None:
    """Проверяет подменённый ответ 500 и возможность повторно загрузить профиль."""
    with allure.step("Check profile loading error and retry"):
        assert_browser_server_error(response, expected_detail)
        page.load_error_alert.check_have_text(expected_detail)
        page.retry_button.check_visible()
        page.retry_button.check_enabled()
        page.loading_status.check_hidden()
        page.profile_form.first_name_input.check_hidden()


def assert_browser_profile_response(response: BrowserResponse, expected_user: UserSchema) -> None:
    """Проверяет реальный успешный ответ браузера и все поля нужного пользователя."""
    with allure.step("Check successful browser profile response"):
        assert_status_code(response.status, HTTPStatus.OK)
        get_user_response_data = GetUserResponseSchema.model_validate_json(response.body())
        assert_user(actual=get_user_response_data.user, expected=expected_user)


def assert_profile_save_failed(
    page: ProfilePage,
    response: BrowserResponse,
    original_user: UserSchema,
    draft_user: UserSchema,
    expected_detail: str,
) -> None:
    """Проверяет ошибку 500, сохранённый ввод и доступность повторного Save."""
    with allure.step("Check profile save error and the retained draft"):
        assert_browser_server_error(response, expected_detail)
        log_model("Expected retained profile draft", draft_user)
        page.profile_form.error_alert.check_have_text(expected_detail)
        page.profile_form.saved_alert.check_hidden()
        page.profile_form.check_values(
            first_name=draft_user.first_name,
            last_name=draft_user.last_name,
            middle_name=draft_user.middle_name,
            email=draft_user.email,
        )
        page.navbar.check_visible(first_name=original_user.first_name, last_name=original_user.last_name)
        page.profile_form.saving_status.check_hidden()
        page.profile_form.save_button.check_enabled()
