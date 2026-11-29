from collections.abc import Callable

import allure
import pytest

from clients.users.private_users_client import PrivateUsersClient
from clients.users.user_schema import CreateUserRequestSchema
from fixtures.users import AuthenticatedAccount
from pages.authentication.login_page import LoginPage
from pages.authentication.registration_page import RegistrationPage
from pages.courses.courses_list_page import CoursesListPage
from testdata.factories import generate_user_request
from tools.assertions.authentication_ui import (
    assert_authenticated_courses_page,
    assert_browser_login_profile,
    assert_login_form_ready,
    assert_registered_user_persisted,
)
from tools.routes import AppRoute

pytestmark = pytest.mark.e2e


@allure.epic("QA Course App")
@allure.feature("Authentication")
@allure.parent_suite("E2E")
@allure.suite("Authentication")
@allure.sub_suite("Registration and sign-in")
class TestRegistration:
    @allure.title("Register through UI, sign out and log in to the same account")
    def test_registered_user_can_log_in_again(
        self,
        registration_page: RegistrationPage,
        login_page: LoginPage,
        authentication_courses_page: CoursesListPage,
        register_user_through_ui: Callable[[CreateUserRequestSchema], AuthenticatedAccount],
    ) -> None:
        """Проверяет регистрацию, сохранение сессии и повторный вход через формы UI."""
        create_user_request = generate_user_request()
        registration_page.visit(AppRoute.REGISTRATION)
        registration_page.registration_form.fill(
            email=str(create_user_request.email),
            first_name=create_user_request.first_name,
            last_name=create_user_request.last_name,
            middle_name=create_user_request.middle_name,
            password=create_user_request.password,
        )

        registered_account = register_user_through_ui(create_user_request)
        user_id = registered_account.user.response.user.id
        users_client = PrivateUsersClient(registered_account.client)
        assert_registered_user_persisted(users_client.get_user_me_api(), create_user_request, user_id)

        authentication_courses_page.reload()
        assert_authenticated_courses_page(authentication_courses_page, create_user_request)
        authentication_courses_page.sidebar.click_logout()
        assert_login_form_ready(login_page)
        assert_registered_user_persisted(users_client.get_user_me_api(), create_user_request, user_id)

        login_page.login_form.fill(email=str(create_user_request.email), password=create_user_request.password)
        login_response, get_user_response = login_page.submit_login()
        assert_browser_login_profile(login_response, get_user_response, create_user_request, user_id)
        assert_authenticated_courses_page(authentication_courses_page, create_user_request)
