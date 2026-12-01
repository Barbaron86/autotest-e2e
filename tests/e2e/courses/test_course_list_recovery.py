from http import HTTPStatus

import allure
import pytest

from fixtures.courses import CourseFixture
from pages.courses.courses_list_page import CoursesListPage
from tools.assertions.course_visibility import assert_course_list_loading_failed, assert_course_list_recovered
from tools.error_messages import MockErrorMessage
from tools.routes import APIRoutes
from tools.routing import ApiMock

pytestmark = [pytest.mark.e2e, pytest.mark.courses]


@allure.epic("QA Course App")
@allure.feature("Courses")
@allure.parent_suite("E2E")
@allure.suite("Courses")
@allure.sub_suite("Course list")
class TestCourseListRecovery:
    @allure.title("Reload courses through Retry after a server error")
    def test_retry_courses_loading_after_server_error(
        self,
        courses_list_page: CoursesListPage,
        function_course: CourseFixture,
        api_mock: ApiMock,
    ) -> None:
        """После подменённого HTTP 500 повторно загружает реальный курс через Retry."""
        course = function_course.response.course
        user_id = function_course.request.created_by_user_id
        api_mock.fulfill(
            method="GET",
            target=f"{APIRoutes.COURSES}?userId={user_id}",
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
            body={"detail": MockErrorMessage.SERVER_ERROR},
            times=1,
        )

        get_courses_response = courses_list_page.visit_with_list_response(user_id)
        assert_course_list_loading_failed(
            courses_list_page, get_courses_response, course.id, MockErrorMessage.SERVER_ERROR
        )

        retry_get_courses_response = courses_list_page.retry_loading(user_id)
        assert_course_list_recovered(courses_list_page, retry_get_courses_response, course.id, function_course.request)
