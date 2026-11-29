from http import HTTPStatus

import allure
from httpx import Response
from loguru import logger
from playwright.sync_api import Response as BrowserResponse

from clients.courses.courses_schema import (
    CourseSchema,
    GetCourseResponseSchema,
    UpdateCourseRequestSchema,
    UpdateCourseResponseSchema,
)
from pages.courses.create_course_page import CreateCoursePage
from tools.assertions.base import assert_status_code
from tools.assertions.courses import assert_update_course_response
from tools.routes import AppRoute

logger = logger.bind(component="COURSE_EDITING", diagnostic_safe=True)


def assert_browser_course_updated(
    response: BrowserResponse, expected: UpdateCourseRequestSchema, original: CourseSchema
) -> None:
    """Сверяет браузерный ответ PATCH с введёнными данными и исходным UUID курса."""
    with allure.step("Check course update response"):
        logger.debug("Checking UI update of course {}", original.id)
        assert_status_code(response.status, HTTPStatus.OK)
        updated = UpdateCourseResponseSchema.model_validate_json(response.body())
        assert_update_course_response(expected, updated, original)


def assert_updated_course_persisted(
    response: Response, expected: UpdateCourseRequestSchema, original: CourseSchema
) -> None:
    """Проверяет сохранение изменений того же курса независимым GET."""
    with allure.step("Check course changes through an independent API read"):
        logger.debug("Checking persisted changes of course {}", original.id)
        assert_status_code(response.status_code, HTTPStatus.OK)
        updated = GetCourseResponseSchema.model_validate_json(response.content)
        assert_update_course_response(expected, UpdateCourseResponseSchema(course=updated.course), original)


@allure.step("Check updated course editor after reload")
def assert_updated_course_editor(editor: CreateCoursePage, course_id: str, expected: UpdateCourseRequestSchema) -> None:
    """Проверяет UUID, все изменённые поля и загрузку обложки после обновления страницы."""
    logger.debug("Checking reloaded course editor {}", course_id)
    editor.check_current_url(AppRoute.EDIT_COURSE.format(course_id=course_id))
    editor.form.check_visible(
        title=expected.title or "",
        description=expected.description or "",
        estimated_time=expected.estimated_time or "",
        min_score=str(expected.min_score),
        max_score=str(expected.max_score),
    )
    editor.image_upload_widget.check_visible(is_image_uploaded=True, is_removable=False)
