from collections.abc import Callable, Iterator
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


@dataclass(frozen=True)
class UserFixture:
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


@pytest.fixture
def authenticated_account(public_users_client: PublicUsersClient) -> Iterator[AuthenticatedAccount]:
    """Создаёт отдельный аккаунт и сессию для одного теста.

    При завершении удаляет аккаунт и закрывает HTTP-клиент. Если начальный
    вход не удался, для удаления выполняет повторную аутентификацию.

    Args:
        public_users_client: Клиент, регистрирующий отдельный тестовый аккаунт.

    Yields:
        Проверенные данные пользователя и его HTTP-клиент с собственной
        серверной сессией. Браузер входит в этот аккаунт независимо.
    """
    create_request = generate_user_request()
    create_response = public_users_client.create_user_api(create_request)
    create_response.raise_for_status()
    user_id = CreatedUserId.model_validate_json(create_response.content).id
    credentials = AuthenticationUserSchema(email=create_request.email, password=create_request.password)

    client = None
    try:
        client = get_private_http_client(credentials)
        user = CreateUserResponseSchema.model_validate_json(create_response.content)
        assert_create_user_response(create_request, user)
        yield AuthenticatedAccount(UserFixture(create_request, user), client)
    finally:
        cleanup_client = client
        if cleanup_client is None:
            cleanup_client = get_private_http_client(credentials)
        try:
            delete_owned_resource(user_id, PrivateUsersClient(cleanup_client).delete_user_api)
        finally:
            cleanup_client.close()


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
    registration_page: RegistrationPage, authentication_courses_page: CoursesListPage
) -> Iterator[Callable[[CreateUserRequestSchema], AuthenticatedAccount]]:
    """Регистрирует аккаунт через UI и управляет независимой API-сессией.

    После POST сохраняет UUID до подробных проверок и автоматического входа.
    При завершении удаляет аккаунт даже при ошибке последующего login в UI.
    """
    user_id: str | None = None
    credentials: AuthenticationUserSchema | None = None
    client: Client | None = None

    def register(request: CreateUserRequestSchema) -> AuthenticatedAccount:
        """Отправляет подготовленную форму и проверяет вход в созданный аккаунт."""
        nonlocal user_id, credentials, client
        credentials = AuthenticationUserSchema(email=request.email, password=request.password)
        registration_response = registration_page.submit_registration()
        if registration_response.ok:
            user_id = CreatedUserId.model_validate_json(registration_response.body()).id
        response_data = assert_browser_registration_response(registration_response, request)
        assert_authenticated_courses_page(authentication_courses_page, request)
        client = get_private_http_client(credentials)
        return AuthenticatedAccount(UserFixture(request, response_data), client)

    try:
        yield register
    finally:
        if user_id is not None and credentials is not None:
            cleanup_client = client
            if cleanup_client is None:
                cleanup_client = get_private_http_client(credentials)
            try:
                delete_owned_resource(user_id, PrivateUsersClient(cleanup_client).delete_user_api)
            finally:
                cleanup_client.close()
