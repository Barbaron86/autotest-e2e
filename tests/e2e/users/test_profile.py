import allure
import pytest

from clients.users.private_users_client import PrivateUsersClient
from fixtures.users import UserFixture
from pages.profile.profile_page import ProfilePage
from tools.assertions.profile import assert_profile_displayed, assert_profile_persisted, assert_profile_saved
from tools.fakers import fake
from tools.routes import AppRoute

pytestmark = pytest.mark.e2e


@allure.epic("QA Course App")
@allure.feature("Profile")
@allure.parent_suite("E2E")
@allure.suite("Profile")
@allure.sub_suite("Personal details")
class TestProfile:
    @allure.title("Update first name through the profile and keep it after reload")
    def test_update_first_name(
        self,
        profile_page: ProfilePage,
        function_user: UserFixture,
        private_users_client: PrivateUsersClient,
    ) -> None:
        """Проверяет обновление имени в профиле, шапке приложения и API."""
        original_user = function_user.response.user
        first_name = f"{original_user.first_name} {fake.first_name()}"
        expected_user = original_user.model_copy(update={"first_name": first_name})

        profile_page.visit(AppRoute.DASHBOARD)
        profile_page.navbar.click_profile()
        assert_profile_displayed(profile_page, original_user)

        profile_page.profile_form.fill_first_name(first_name)
        profile_page.profile_form.click_save_button()
        assert_profile_saved(profile_page, expected_user)

        get_user_me_response = private_users_client.get_user_me_api()
        assert_profile_persisted(get_user_me_response, expected_user)

        profile_page.reload()
        assert_profile_displayed(profile_page, expected_user)
