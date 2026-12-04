from collections.abc import Callable, Iterator
from dataclasses import dataclass
from functools import partial

import pytest
from playwright.sync_api import Response

from clients.courses.courses_client import CoursesClient
from clients.courses.courses_schema import CreateCourseResponseSchema
from clients.files.files_client import FilesClient
from clients.files.files_schema import CreateFileResponseSchema
from fixtures.courses import CourseFixture
from fixtures.resources import CreatedCourseId, CreatedFileId, delete_owned_resource
from pages.courses.create_course_page import CreateCoursePage
from tools.assertions.course_creation import assert_browser_cover_upload_succeeded, assert_course_creation_responses
from tools.cleanup import CleanupManager


@dataclass(frozen=True)
class CourseCreation:
    uploaded: CreateFileResponseSchema
    created: CreateCourseResponseSchema
    request_body: str | None


@pytest.fixture
def save_course_with_cover(
    create_course_page: CreateCoursePage,
    courses_client: CoursesClient,
    files_client: FilesClient,
    cleanup_manager: CleanupManager,
) -> Iterator[Callable[[], CourseCreation]]:
    """Предоставляет функцию сохранения нового курса с обложкой через UI.

    После успешной загрузки регистрирует удаление обложки. Если курс создан,
    регистрирует его удаление по UUID до проверки полной модели ответа.
    При очистке курс удаляется раньше обложки.

    Args:
        create_course_page: Редактор, который тест заполняет перед сохранением.
        courses_client: Клиент для удаления курса тестового аккаунта.
        files_client: Клиент для удаления обложки тестового аккаунта.
        cleanup_manager: Менеджер очистки текущего теста.

    Yields:
        Функция сохранения, возвращающая модели курса и обложки вместе с
        телом запроса создания курса, отправленного браузером.
    """

    def register_uploaded_cover(response: Response) -> None:
        """Регистрирует удаление файла по ID сразу после успешной загрузки."""
        assert_browser_cover_upload_succeeded(response)
        uploaded = CreatedFileId.model_validate_json(response.body())
        cleanup_manager.register(partial(delete_owned_resource, uploaded.id, files_client.delete_file_api))

    def save() -> CourseCreation:
        """Нажимает сохранение и возвращает проверенные результаты обоих запросов."""
        cover_response, course_response = create_course_page.submit_new_course(register_uploaded_cover)
        if course_response.ok:
            created = CreatedCourseId.model_validate_json(course_response.body())
            cleanup_manager.register(partial(delete_owned_resource, created.id, courses_client.delete_course_api))
        uploaded, course = assert_course_creation_responses(cover_response, course_response)
        return CourseCreation(uploaded, course, course_response.request.post_data)

    yield save


@pytest.fixture
def save_course_changes_with_cover(
    function_course: CourseFixture,
    create_course_page: CreateCoursePage,
    courses_client: CoursesClient,
    files_client: FilesClient,
    cleanup_manager: CleanupManager,
) -> Iterator[Callable[[], tuple[Response, str]]]:
    """Предоставляет функцию сохранения курса с новой обложкой через UI.

    Сразу после загрузки новой обложки регистрирует её удаление, затем
    повторно регистрирует удаление курса. Менеджер выполняет действия
    в обратном порядке, поэтому курс удаляется раньше новой обложки.
    При повторной попытке удалить курс допустим HTTP 404.

    Args:
        function_course: Данные курса, который редактирует тест.
        create_course_page: Редактор, заполненный тестом перед сохранением.
        courses_client: Клиент для удаления курса.
        files_client: Клиент для удаления новой обложки.
        cleanup_manager: Менеджер очистки текущего теста.

    Yields:
        Функция сохранения, возвращающая ответ PATCH и UUID новой обложки.
    """

    def register_uploaded_cover(response: Response) -> None:
        """Регистрирует файл и курс на удаление до проверки полного ответа."""
        assert_browser_cover_upload_succeeded(response)
        uploaded = CreatedFileId.model_validate_json(response.body())
        cleanup_manager.register(partial(delete_owned_resource, uploaded.id, files_client.delete_file_api))
        cleanup_manager.register(
            partial(delete_owned_resource, function_course.response.course.id, courses_client.delete_course_api)
        )

    def save() -> tuple[Response, str]:
        """Сохраняет заполненный редактор и возвращает ответ курса и UUID обложки."""
        upload_response, course_response = create_course_page.save_course_with_cover(
            function_course.response.course.id, register_uploaded_cover
        )
        uploaded = CreateFileResponseSchema.model_validate_json(upload_response.body())
        return course_response, uploaded.file.id

    yield save
