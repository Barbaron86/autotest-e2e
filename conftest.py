"""Подключение фикстур и плагинов pytest для сквозных тестов."""

import os
import shlex

import pytest

from tools.logger import configure_logging

pytest_plugins = (
    "tools.allure.artifacts",
    "tools.allure.environment",
    "fixtures.api",
    "fixtures.users",
    "fixtures.files",
    "fixtures.courses",
    "fixtures.browsers",
    "fixtures.pages",
    "fixtures.ui_courses",
    "fixtures.cleanup",
    "tools.allure.logs",
)


def pytest_configure(config: pytest.Config) -> None:
    """Настраивает логирование, Allure и браузерные артефакты."""
    configure_logging()
    config.option.attach_capture = False

    ini_args = config.getini("addopts")
    env_args = shlex.split(os.getenv("PYTEST_ADDOPTS", ""))
    cli_args = config.invocation_params.args

    args = (*ini_args, *env_args, *cli_args)
    explicit_options = {arg.partition("=")[0] for arg in args}

    browser_defaults = {
        "tracing": "on",
        "screenshot": "only-on-failure",
        "video": "retain-on-failure",
    }

    for name, default in browser_defaults.items():
        if f"--{name}" in explicit_options:
            continue

        current_value = config.getoption(name, default=None)
        if current_value == "off":
            setattr(config.option, name, default)


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Запрещает включать unit-тесты в предметный Allure-отчёт."""
    if not config.getoption("allure_report_dir", default=None):
        return

    if any(item.get_closest_marker("unit") for item in items):
        raise pytest.UsageError(
            "Запустите unit-тесты отдельно: pytest tests/unit -m unit --noconftest --disable-plugin-autoload"
        )
