from http import HTTPStatus

import allure
from httpx import Response

from clients.users.user_schema import GetUserResponseSchema, UserSchema
from pages.profile.profile_page import ProfilePage
from tools.assertions.base import assert_status_code
from tools.assertions.users import assert_user
from tools.logger import log_model


@allure.step("Check displayed profile and navbar")
def assert_profile_displayed(page: ProfilePage, expected_user: UserSchema) -> None:
    """Сверяет поля формы и приветствие с данными тестового пользователя."""
    log_model("Expected displayed profile", expected_user)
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
    assert_profile_displayed(page, expected_user)


@allure.step("Check the persisted profile through GET /users/me")
def assert_profile_persisted(response: Response, expected_user: UserSchema) -> None:
    """Сверяет UUID и поля профиля, полученные независимым API-запросом."""
    assert_status_code(response.status_code, HTTPStatus.OK)
    get_user_me_response_data = GetUserResponseSchema.model_validate_json(response.content)
    assert_user(actual=get_user_me_response_data.user, expected=expected_user)
