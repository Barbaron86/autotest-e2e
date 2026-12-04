from collections.abc import Callable
from dataclasses import dataclass

import pytest
from httpx import Client

from clients.private_http_builder import AuthenticationUserSchema, get_private_http_client
from clients.users.private_users_client import PrivateUsersClient
from clients.users.public_users_client import PublicUsersClient
from clients.users.user_schema import CreateUserRequestSchema, CreateUserResponseSchema
from fixtures.resources import CreatedUserId, delete_owned_resource
from pages.authentication.registration_page import RegistrationPage
from pages.courses.courses_list_page import CoursesListPage
from testdata.factories import generate_user_request
from tools.assertions.authentication_ui import assert_authenticated_courses_page, assert_browser_registration_response
from tools.assertions.users import assert_create_user_response
from tools.cleanup import CleanupManager


@dataclass(frozen=True)
class UserFixture:
    """Данные регистрации и созданный тестовый пользователь."""

    request: CreateUserRequestSchema
    response: CreateUserResponseSchema

    @property
    def authentication_user(self) -> AuthenticationUserSchema:
        """Возвращает данные регистрации в формате клиента аутентификации."""
        return AuthenticationUserSchema(email=self.request.email, password=self.request.password)


@dataclass(frozen=True)
class AuthenticatedAccount:
    """Тестовый пользователь и его отдельная API-сессия с Cookie Jar."""

    user: UserFixture
    client: Client


def _delete_account(user_id: str, credentials: AuthenticationUserSchema, client: Client | None) -> None:
    """Удаляет тестовый аккаунт и закрывает его HTTPX-клиент.

    Если клиент не успел авторизоваться, выполняет отдельный вход
    для удаления. Закрывает транспорт даже при ошибке DELETE.

    Args:
        user_id: UUID аккаунта, созданного тестом.
        credentials: Данные для повторного входа при очистке.
        client: Клиент, открытый при подготовке аккаунта, если вход удался.
    """
    cleanup_client = client if client is not None else get_private_http_client(credentials)
    try:
        delete_owned_resource(user_id, PrivateUsersClient(cleanup_client).delete_user_api)
    finally:
        cleanup_client.close()


@pytest.fixture
def authenticated_account(
    public_users_client: PublicUsersClient, cleanup_manager: CleanupManager
) -> AuthenticatedAccount:
    """Создаёт отдельный аккаунт и сессию для одного теста.

    Регистрирует удаление по UUID сразу после создания аккаунта, перед
    входом и проверкой полной модели ответа.

    Args:
        public_users_client: Клиент для регистрации тестового аккаунта.
        cleanup_manager: Менеджер, который удалит аккаунт и закроет его клиент.

    Returns:
        Проверенные данные пользователя и его HTTPX-клиент с собственной
        серверной сессией. Браузер входит в этот аккаунт независимо.
    """
    create_request = generate_user_request()
    create_response = public_users_client.create_user_api(create_request)
    create_response.raise_for_status()
    user_id = CreatedUserId.model_validate_json(create_response.content).id
    credentials = AuthenticationUserSchema(email=create_request.email, password=create_request.password)
    client: Client | None = None

    def cleanup_account() -> None:
        """Удаляет созданный аккаунт и закрывает его транспорт."""
        _delete_account(user_id, credentials, client)

    cleanup_manager.register(cleanup_account)
    client = get_private_http_client(credentials)
    user = CreateUserResponseSchema.model_validate_json(create_response.content)
    assert_create_user_response(create_request, user)
    return AuthenticatedAccount(UserFixture(create_request, user), client)


@pytest.fixture
def function_user(authenticated_account: AuthenticatedAccount) -> UserFixture:
    """Предоставляет запрос регистрации и ответ с ID тестового аккаунта."""
    return authenticated_account.user


@pytest.fixture
def authenticated_http_client(authenticated_account: AuthenticatedAccount) -> Client:
    """Предоставляет доменным клиентам теста общий транспорт с Cookie Jar."""
    return authenticated_account.client


@pytest.fixture
def register_user_through_ui(
    registration_page: RegistrationPage,
    authentication_courses_page: CoursesListPage,
    cleanup_manager: CleanupManager,
) -> Callable[[CreateUserRequestSchema], AuthenticatedAccount]:
    """Возвращает функцию UI-регистрации с независимой API-сессией.

    Каждый вызов регистрирует очистку своего аккаунта сразу после получения
    UUID из POST, до проверки модели ответа и результата входа в браузере.

    Args:
        registration_page: Страница с подготовленной формой регистрации.
        authentication_courses_page: Страница, открываемая после успешного входа.
        cleanup_manager: Менеджер, который удалит созданные аккаунты и закроет их клиенты.

    Returns:
        Функция, которая принимает данные заполненной формы и возвращает
        проверенный аккаунт с авторизованным HTTPX-клиентом.
    """

    def register(request: CreateUserRequestSchema) -> AuthenticatedAccount:
        """Отправляет заполненную форму и проверяет вход в созданный аккаунт.

        Args:
            request: Данные, введённые в форму регистрации.

        Returns:
            Созданный аккаунт и его отдельная API-сессия.
        """
        credentials = AuthenticationUserSchema(email=request.email, password=request.password)
        client: Client | None = None
        registration_response = registration_page.submit_registration()

        if registration_response.ok:
            user_id = CreatedUserId.model_validate_json(registration_response.body()).id

            def cleanup_account() -> None:
                """Удаляет аккаунт, созданный текущим вызовом регистрации."""
                _delete_account(user_id, credentials, client)

            cleanup_manager.register(cleanup_account)

        response_data = assert_browser_registration_response(registration_response, request)
        assert_authenticated_courses_page(authentication_courses_page, request)
        client = get_private_http_client(credentials)
        return AuthenticatedAccount(UserFixture(request, response_data), client)

    return register
