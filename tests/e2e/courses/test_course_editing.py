from collections.abc import Callable
from pathlib import Path

import allure
import pytest
from playwright.sync_api import Response

from clients.courses.courses_client import CoursesClient
from clients.courses.courses_schema import UpdateCourseRequestSchema
from clients.files.files_client import FilesClient
from fixtures.courses import CourseFixture
from pages.courses.create_course_page import CreateCoursePage
from testdata.factories import CourseFormData
from tools.assertions.course_creation import assert_created_course_editor, assert_created_cover_content
from tools.assertions.course_editing import (
    assert_browser_course_updated,
    assert_updated_course_editor,
    assert_updated_course_persisted,
)
from tools.assertions.course_visibility import assert_browser_cover_response
from tools.fakers import different_sentence, estimated_time

pytestmark = [pytest.mark.e2e, pytest.mark.courses]


@allure.epic("QA Course App")
@allure.feature("Courses")
@allure.parent_suite("E2E")
@allure.suite("Courses")
@allure.sub_suite("Course editor")
class TestCourseEditing:
    @allure.title("Edit a course and replace its cover")
    def test_edit_course_and_replace_cover(
        self,
        function_course: CourseFixture,
        create_course_page: CreateCoursePage,
        courses_client: CoursesClient,
        files_client: FilesClient,
        replacement_cover_image: Path,
        save_course_changes_with_cover: Callable[[], tuple[Response, str]],
    ) -> None:
        """Меняет поля и обложку через UI, проверяет GET и повторное открытие редактора."""
        original_course = function_course.response.course
        course_data = CourseFormData(
            title=different_sentence(original_course.title),
            description=different_sentence(original_course.description),
            estimated_time=estimated_time(min_weeks=11, max_weeks=20),
            min_score=(original_course.min_score or 0) + 1,
            max_score=(original_course.max_score or 0) + 1,
        )

        create_course_page.visit_course(original_course.id)
        assert_created_course_editor(create_course_page, original_course.id, function_course.request)
        create_course_page.form.fill(
            title=course_data.title,
            description=course_data.description,
            estimated_time=course_data.estimated_time,
            min_score=str(course_data.min_score),
            max_score=str(course_data.max_score),
        )
        create_course_page.image_upload_widget.upload_preview_image(replacement_cover_image)
        update_course_response, uploaded_file_id = save_course_changes_with_cover()
        update_course_request = UpdateCourseRequestSchema(**course_data.model_dump(), preview_file_id=uploaded_file_id)

        assert_browser_course_updated(update_course_response, update_course_request, original_course)
        get_course_response = courses_client.get_course_api(original_course.id)
        assert_updated_course_persisted(get_course_response, update_course_request, original_course)
        assert_created_cover_content(
            files_client.get_file_content_api(uploaded_file_id), replacement_cover_image.read_bytes()
        )

        cover_response = create_course_page.reload_with_cover(uploaded_file_id)
        assert_browser_cover_response(cover_response, replacement_cover_image)
        assert_updated_course_editor(create_course_page, original_course.id, update_course_request)
