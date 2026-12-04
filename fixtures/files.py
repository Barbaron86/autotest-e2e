from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from uuid import uuid4

import pytest

from clients.files.files_client import FilesClient
from clients.files.files_schema import CreateFileRequestSchema, CreateFileResponseSchema
from fixtures.resources import CreatedFileId, delete_owned_resource
from tools.assertions.files import assert_create_file_response
from tools.cleanup import CleanupManager


@dataclass(frozen=True)
class FileFixture:
    request: CreateFileRequestSchema
    response: CreateFileResponseSchema


@pytest.fixture
def cover_image() -> Path:
    """Возвращает путь к PNG, который используется как исходная обложка."""
    return Path(__file__).resolve().parents[1] / "testdata" / "files" / "cover.png"


@pytest.fixture
def replacement_cover_image() -> Path:
    """Возвращает второе PNG с отличающимся содержимым для замены обложки."""
    return Path(__file__).resolve().parents[1] / "testdata" / "files" / "replacement-cover.png"


@pytest.fixture
def create_file(
    files_client: FilesClient, cover_image: Path, cleanup_manager: CleanupManager
) -> Callable[[], FileFixture]:
    """Возвращает фабрику для загрузки PNG в тестовом аккаунте.

    Каждый вызов фабрики загружает файл под уникальным именем и регистрирует
    его удаление по UUID до проверки полной модели ответа. При очистке
    допустим HTTP 404, если файл уже удалён.

    Args:
        files_client: Клиент файлов тестового аккаунта.
        cover_image: Путь к изображению для загрузки.
        cleanup_manager: Менеджер очистки текущего теста.

    Returns:
        Функция, которая возвращает запрос загрузки и проверенный ответ API.
    """

    def factory() -> FileFixture:
        """Загружает один PNG и регистрирует его удаление."""
        request = CreateFileRequestSchema(filename=f"cover-{uuid4().hex}.png", upload_file=cover_image)
        response = files_client.create_file_api(request)

        response.raise_for_status()

        file_id = CreatedFileId.model_validate_json(response.content).id

        cleanup_manager.register(partial(delete_owned_resource, file_id, files_client.delete_file_api))

        created = CreateFileResponseSchema.model_validate_json(response.content)
        assert_create_file_response(request, created)

        return FileFixture(request, created)

    return factory


@pytest.fixture
def function_file(create_file: Callable[[], FileFixture]) -> FileFixture:
    """Загружает один файл при подготовке теста.

    Args:
        create_file: Фабрика загрузки файла с регистрацией очистки.

    Returns:
        Запрос загрузки и проверенный ответ API.
    """
    return create_file()
