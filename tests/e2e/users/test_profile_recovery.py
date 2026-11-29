from collections.abc import Callable

import allure
import pytest

from clients.users.private_users_client import PrivateUsersClient
from fixtures.users import UserFixture
from pages.profile.profile_page import ProfilePage
from tools.assertions.profile import (
    assert_browser_profile_response,
    assert_profile_displayed,
    assert_profile_load_failed,
    assert_profile_navigation_ready,
    assert_profile_persisted,
    assert_profile_save_failed,
    assert_profile_saved,
)
from tools.error_messages import MockErrorMessage
from tools.fakers import fake
from tools.routes import APIRoutes, AppRoute

pytestmark = pytest.mark.e2e


@allure.epic("QA Course App")
@allure.feature("Profile")
@allure.parent_suite("E2E")
@allure.suite("Profile")
@allure.sub_suite("Personal details")
class TestProfileRecovery:
    @allure.title("Load the profile after a server error using Retry")
    def test_retry_loading_profile_after_server_error(
        self,
        profile_page: ProfilePage,
        function_user: UserFixture,
        fail_next_api_request: Callable[[str, str, str], None],
    ) -> None:
        """После ошибки GET профиля загружает данные того же аккаунта кнопкой Retry."""
        expected_user = function_user.response.user
        profile_page.visit(AppRoute.DASHBOARD)
        assert_profile_navigation_ready(profile_page, expected_user)
        fail_next_api_request("GET", f"{APIRoutes.USERS}/me", MockErrorMessage.SERVER_ERROR)

        get_profile_response = profile_page.open_from_navbar()
        assert_profile_load_failed(profile_page, get_profile_response, MockErrorMessage.SERVER_ERROR)

        retry_profile_response = profile_page.retry_load()
        assert_browser_profile_response(retry_profile_response, expected_user)
        assert_profile_displayed(profile_page, expected_user)

    @allure.title("Save the retained profile changes after a server error")
    def test_retry_saving_profile_after_server_error(
        self,
        profile_page: ProfilePage,
        function_user: UserFixture,
        private_users_client: PrivateUsersClient,
        fail_next_api_request: Callable[[str, str, str], None],
    ) -> None:
        """Сохраняет введённое имя при ошибке PATCH и успешно повторяет Save."""
        original_user = function_user.response.user
        expected_user = original_user.model_copy(
            update={"first_name": f"{original_user.first_name} {fake.first_name()}"}
        )
        profile_page.visit(AppRoute.PROFILE)
        assert_profile_displayed(profile_page, original_user)
        profile_page.profile_form.fill_first_name(expected_user.first_name)
        fail_next_api_request("PATCH", f"{APIRoutes.USERS}/{original_user.id}", MockErrorMessage.SERVER_ERROR)

        update_profile_response = profile_page.save_changes(original_user.id)
        assert_profile_save_failed(
            profile_page, update_profile_response, original_user, expected_user, MockErrorMessage.SERVER_ERROR
        )
        get_user_me_response = private_users_client.get_user_me_api()
        assert_profile_persisted(get_user_me_response, original_user)

        retry_update_profile_response = profile_page.save_changes(original_user.id)
        assert_browser_profile_response(retry_update_profile_response, expected_user)
        assert_profile_saved(profile_page, expected_user)
        get_updated_user_me_response = private_users_client.get_user_me_api()
        assert_profile_persisted(get_updated_user_me_response, expected_user)

        profile_page.reload()
        assert_profile_displayed(profile_page, expected_user)
