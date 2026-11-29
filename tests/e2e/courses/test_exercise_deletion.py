import allure
import pytest

from clients.courses.courses_client import CoursesClient
from clients.exercises.exercises_client import ExercisesClient
from clients.exercises.exercises_schema import ExerciseSchema
from fixtures.courses import CourseFixture
from pages.courses.create_course_page import CreateCoursePage
from tools.assertions.exercise_workflow import (
    assert_course_exercises_editor,
    assert_exercise_deleted_in_editor,
    assert_only_expected_exercise_remains,
)

pytestmark = [pytest.mark.e2e, pytest.mark.courses]


@allure.epic("QA Course App")
@allure.feature("Exercises")
@allure.parent_suite("E2E")
@allure.suite("Exercises")
@allure.sub_suite("Exercise editor")
class TestExerciseDeletion:
    @allure.title("Delete one exercise and keep the course and its other exercise")
    def test_delete_exercise_preserves_course_and_other_exercise(
        self,
        function_course: CourseFixture,
        create_course_page: CreateCoursePage,
        courses_client: CoursesClient,
        exercises_client: ExercisesClient,
        two_course_exercises: tuple[ExerciseSchema, ExerciseSchema],
    ) -> None:
        """Удаляет одно из двух упражнений и проверяет сохранность второго после обновления страницы."""
        course = function_course.response.course
        deleted_exercise, surviving_exercise = two_course_exercises

        create_course_page.visit_course(course.id)
        assert_course_exercises_editor(create_course_page, course.title, [deleted_exercise, surviving_exercise])

        delete_exercise_response = create_course_page.delete_existing_exercise(deleted_exercise.id)
        assert_exercise_deleted_in_editor(create_course_page, deleted_exercise.id, delete_exercise_response)
        assert_only_expected_exercise_remains(
            courses_client, exercises_client, course, deleted_exercise.id, surviving_exercise
        )
        assert_course_exercises_editor(create_course_page, course.title, [surviving_exercise])

        create_course_page.reload()
        assert_course_exercises_editor(create_course_page, course.title, [surviving_exercise])
