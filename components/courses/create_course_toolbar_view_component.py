import allure
from playwright.sync_api import Locator, Page

from components.base_component import BaseComponent
from elements.button import Button
from elements.text import Text


class CreateCourseToolbarViewComponent(BaseComponent):
    def __init__(self, root: Page | Locator) -> None:
        """Связывает заголовок редактора, сохранение и причину блокировки кнопки."""
        super().__init__(root)
        self.title = Text(root, "create-course-toolbar-title-text")
        self.save_button = Button(root, "create-course-toolbar-create-course-button")
        self.blocked_message = Text(root, "course-save-blocked-message")

    @allure.step("Check visible course editor toolbar")
    def check_visible(self, title: str = "Create course", is_save_disabled: bool = True) -> None:
        """Сверяет заголовок редактора и доступность кнопки сохранения.

        Args:
            title: Ожидаемый заголовок режима создания или редактирования.
            is_save_disabled: Ожидается недоступная кнопка при True,
                доступная кнопка при False.
        """
        self.title.check_visible()
        self.title.check_have_text(title)
        self.save_button.check_visible()
        if is_save_disabled:
            self.save_button.check_disabled()
        else:
            self.save_button.check_enabled()

    @allure.step("Save course details")
    def click_save_button(self) -> None:
        """Нажимает сохранение деталей курса в текущем режиме редактора."""
        self.save_button.click()
