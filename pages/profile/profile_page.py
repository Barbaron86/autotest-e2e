import allure
from playwright.sync_api import Page, Response

from components.navigation.navbar_component import NavbarComponent
from components.navigation.sidebar_component import SidebarComponent
from components.profile.profile_form_component import ProfileFormComponent
from elements.button import Button
from elements.text import Text
from pages.base_page import BasePage
from tools.routes import APIRoutes


class ProfilePage(BasePage):
    def __init__(self, page: Page) -> None:
        """Связывает форму профиля и состояния загрузки с вкладкой."""
        super().__init__(page)
        self.navbar = NavbarComponent(page)
        self.sidebar = SidebarComponent(page)
        self.title = Text(page, "profile-title")
        self.profile_form = ProfileFormComponent(page)
        self.load_error_alert = Text(page, "profile-load-error-alert")
        self.retry_button = Button(page, "profile-retry-button")
        self.loading_status = Text(page, "profile-loading-status")

    @allure.step("Open profile and wait for its data")
    def open_from_navbar(self) -> Response:
        """Открывает профиль из шапки и возвращает ответ загрузки данных."""
        return self._wait_for_api_response("GET", f"{APIRoutes.USERS}/me", self.navbar.click_profile)

    @allure.step("Retry loading the profile")
    def retry_load(self) -> Response:
        """Повторяет загрузку профиля кнопкой Retry и возвращает ответ GET."""
        return self._wait_for_api_response("GET", f"{APIRoutes.USERS}/me", self.retry_button.click)

    @allure.step("Save profile and wait for the response")
    def save_changes(self, user_id: str) -> Response:
        """Сохраняет изменения текущего пользователя и возвращает ответ PATCH."""
        return self._wait_for_api_response("PATCH", f"{APIRoutes.USERS}/{user_id}", self.profile_form.click_save_button)
