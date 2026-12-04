from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

import pytest

from clients.courses.courses_client import CoursesClient
from clients.courses.courses_schema import CreateCourseRequestSchema, CreateCourseResponseSchema
from clients.exercises.exercises_client import ExercisesClient
from clients.exercises.exercises_schema import ExerciseSchema
from fixtures.files import FileFixture
from fixtures.resources import CreatedCourseId, delete_owned_resource
from fixtures.users import UserFixture
from testdata.factories import CourseFormData, generate_exercise_request
from tools.assertions.courses import assert_create_course_response
from tools.assertions.exercises import assert_create_exercise_response
from tools.cleanup import CleanupManager
from tools.fakers import different_sentence


@dataclass(frozen=True)
class CourseFixture:
    request: CreateCourseRequestSchema
    response: CreateCourseResponseSchema


@pytest.fixture
def create_course(
    courses_client: CoursesClient,
    function_user: UserFixture,
    create_file: Callable[[], FileFixture],
    cleanup_manager: CleanupManager,
) -> Callable[[CourseFormData], CourseFixture]:
    """Возвращает фабрику для создания курсов с обложками.

    При каждом вызове фабрика загружает обложку и создаёт курс по данным
    формы. Удаление курса регистрируется по UUID до проверки полной модели
    ответа. При очистке курс удаляется раньше его обложки.

    Args:
        courses_client: Клиент курсов тестового аккаунта.
        function_user: Данные владельца создаваемого курса.
        create_file: Фабрика загрузки обложки с регистрацией её удаления.
        cleanup_manager: Менеджер очистки текущего теста.

    Returns:
        Функция, которая принимает данные формы и возвращает запрос
        создания курса и проверенный ответ API.
    """

    def factory(form_data: CourseFormData) -> CourseFixture:
        """Создаёт курс по данным формы и регистрирует его удаление."""

        file = create_file()

        request = form_data.create_request(
            preview_file_id=file.response.file.id,
            created_by_user_id=function_user.response.user.id,
        )
        response = courses_client.create_course_api(request)
        response.raise_for_status()

        course_id = CreatedCourseId.model_validate_json(response.content).id

        cleanup_manager.register(partial(delete_owned_resource, course_id, courses_client.delete_course_api))

        created = CreateCourseResponseSchema.model_validate_json(response.content)
        assert_create_course_response(request, created)

        return CourseFixture(request, created)

    return factory


@pytest.fixture
def function_course(create_course: Callable[[CourseFormData], CourseFixture]) -> CourseFixture:
    """Готовит курс с обложкой и минимальным баллом 0.

    Args:
        create_course: Фабрика создания курса с регистрацией очистки.

    Returns:
        Запрос создания курса и проверенный ответ API.
    """
    return create_course(CourseFormData(min_score=0))


@pytest.fixture
def two_course_exercises(
    function_course: CourseFixture, exercises_client: ExercisesClient
) -> tuple[ExerciseSchema, ExerciseSchema]:
    """Готовит два разных упражнения, которые удалит каскадная очистка курса."""
    course_id = function_course.response.course.id
    first_exercise_request = generate_exercise_request(course_id)
    second_exercise_request = generate_exercise_request(course_id).model_copy(
        update={"title": different_sentence(first_exercise_request.title), "order_index": 1}
    )
    create_first_exercise_response_data = exercises_client.create_exercise(first_exercise_request)
    assert_create_exercise_response(first_exercise_request, create_first_exercise_response_data)
    create_second_exercise_response_data = exercises_client.create_exercise(second_exercise_request)
    assert_create_exercise_response(second_exercise_request, create_second_exercise_response_data)
    return create_first_exercise_response_data.exercise, create_second_exercise_response_data.exercise
