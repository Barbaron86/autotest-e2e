from http import HTTPStatus

import allure
import pytest

from fixtures.users import UserFixture
from pages.authentication.login_page import LoginPage
from pages.courses.courses_list_page import CoursesListPage
from tools.assertions.authentication_ui import (
    assert_authenticated_courses_page,
    assert_browser_login_profile,
    assert_login_server_error,
)
from tools.error_messages import MockErrorMessage
from tools.routes import APIRoutes, AppRoute
from tools.routing import ApiMock

pytestmark = pytest.mark.e2e


@allure.epic("QA Course App")
@allure.feature("Authentication")
@allure.parent_suite("E2E")
@allure.suite("Authentication")
@allure.sub_suite("Registration and sign-in")
class TestLoginRecovery:
    @allure.title("Log in successfully after a temporary server error")
    def test_login_succeeds_after_server_error(
        self,
        login_page: LoginPage,
        authentication_courses_page: CoursesListPage,
        function_user: UserFixture,
        api_mock: ApiMock,
    ) -> None:
        """Повторяет UI-вход после подменённого HTTP 500 и проверяет аккаунт реального сервера."""
        user_request = function_user.request
        user_id = function_user.response.user.id
        login_page.visit(AppRoute.LOGIN)
        login_page.login_form.fill(email=str(user_request.email), password=user_request.password)

        api_mock.fulfill(
            method="POST",
            target=f"{APIRoutes.AUTHENTICATION}/login",
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
            body={"detail": MockErrorMessage.SERVER_ERROR},
            times=1,
        )
        failed_login_response = login_page.submit_login_request()
        assert_login_server_error(
            login_page, failed_login_response, str(user_request.email), MockErrorMessage.SERVER_ERROR
        )

        login_response, get_user_response = login_page.submit_login()
        assert_browser_login_profile(login_response, get_user_response, user_request, user_id)
        assert_authenticated_courses_page(authentication_courses_page, user_request)
