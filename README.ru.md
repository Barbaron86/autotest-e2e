# E2E Test Automation Framework

[English](README.md)

[![CI](https://github.com/Barbaron86/autotest-e2e/actions/workflows/ci.yml/badge.svg)](https://github.com/Barbaron86/autotest-e2e/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![Playwright](https://img.shields.io/badge/Playwright-UI%20Automation-brightgreen)
![HTTPX](https://img.shields.io/badge/HTTPX-API%20Automation-1F2D3D)
![Pytest](https://img.shields.io/badge/Pytest-Test%20Runner-0A9EDC)
![Allure](https://img.shields.io/badge/Allure-Reporting-orange)

Сквозные автотесты учебного приложения **QA Course App** на Python, Playwright
и HTTPX. Тесты выполняют пользовательское действие в браузере и могут отдельным
API-запросом проверить, какие данные сохранились на сервере. API также используется
для подготовки и очистки данных.

Стенд объединяет учебные API- и UI-приложения Никиты Филонова. [QA Course App](https://github.com/Barbaron86/qa-course-app)

[Отчёт Allure](https://barbaron86.github.io/autotest-e2e/) ·
[GitHub Actions](https://github.com/Barbaron86/autotest-e2e/actions)

## 📑 Содержание

[Быстрый старт](#-быстрый-старт) · [Технологии](#-технологии) ·
[Тестовые сценарии](#-тестовые-сценарии) · [Архитектура](#-архитектура) ·
[Структура проекта](#-структура-проекта) · [Запуск тестов](#-запуск-тестов) ·
[Отчёты](#-отчёты) · [Качество кода и CI/CD](#-качество-кода-и-cicd)

## 🚀 Быстрый старт

Для локального запуска E2E нужен доступ к приватному репозиторию `qa-course-app`.
Без стенда можно [запустить unit-тесты](#-запуск-тестов) и посмотреть опубликованный
[отчёт Allure](https://barbaron86.github.io/autotest-e2e/).

Понадобятся **Python 3.12+**, **Poetry 2.x** и запущенный **Docker с Compose v2**
и Linux-контейнерами.

1. Клонируйте `qa-course-app` из аккаунта GitHub с доступом и запустите Docker Compose из каталога стенда.

   ```sh
   docker compose up -d --build --wait
   ```

2. Из каталога `autotest-e2e` установите зависимости и Chromium.

   ```sh
   poetry install
   poetry run playwright install chromium
   ```

3. Из того же каталога запустите E2E и соберите данные для Allure.

   ```sh
   poetry run pytest tests/e2e -m e2e --browser chromium --alluredir=allure-results
   ```

Тесты сами регистрируют аккаунты. Для ручной проверки можно создать аккаунт
через браузер. [Интерфейс](http://127.0.0.1:3000) · [Swagger](http://127.0.0.1:8000/docs)

Для других адресов или таймаута создайте локальный `.env` по образцу
[`.env.example`](.env.example).

| Настройка | Значение по умолчанию | Где используется |
| --- | --- | --- |
| `UI_BASE_URL` | `http://127.0.0.1:3000` | Открытие страниц и API-вход в браузерном контексте |
| `API_BASE_URL` | `http://127.0.0.1:8000` | HTTPX-клиенты используют маршруты с префиксом `/api/v1` |
| `API_TIMEOUT` | 100 секунд | Запросы HTTPX и API-вход в браузерном контексте |

Оба origin должны быть разрешены в `AUTH_TRUSTED_ORIGINS` стенда. Чтобы
остановить стенд и сохранить его данные, выполните `docker compose down`
из `qa-course-app`.

## 🧰 Технологии

| Инструмент | Роль в проекте |
| :--- | :--- |
| **Python 3.12+** | Язык фреймворка и тестов. В CI используется Python 3.12. |
| **Playwright / pytest-playwright** | Действия в браузере, автоматические ожидания, перехват запросов, браузерные фикстуры и артефакты. |
| **HTTPX** | Подготовка данных, API-проверки и очистка с отдельными cookie-сессиями. |
| **pytest** | Запуск тестов, фикстуры и выбор тестов по маркерам. |
| **Pydantic** | Модели запросов и ответов, валидация данных. |
| **Pydantic Settings** | Настройки из переменных окружения и `.env`. |
| **Faker** | Генерация тестовых аккаунтов и бизнес-данных. |
| **Allure / allure-pytest** | Группировка тестов, шаги и вложения, включая Trace и cURL. |
| **Loguru** | HTTP-логи и логи проверок для каждого теста. |
| **Poetry** | Управление зависимостями и виртуальным окружением. |
| **Ruff** | Форматирование и линтинг. |
| **mypy** | Статическая проверка типов. |
| **Docker Compose** | Локальный стенд с React/Nginx, FastAPI и SQLite. |
| **GitHub Actions** | Проверки кода, запуск тестов и публикация отчёта. |

[Зависимости и настройки инструментов](pyproject.toml) · [Зафиксированные версии](poetry.lock)

## 🧪 Тестовые сценарии

| Область | Что проверяем |
| :--- | :--- |
| **Авторизация** | Регистрация, выход, вход в тот же аккаунт и повтор после ошибки входа. |
| **Курсы** | Создание с обложкой, отображение курсов из API, редактирование, замена обложки, каскадное удаление и повтор загрузки списка. |
| **Упражнения** | Сохранение отдельно от данных курса и удаление одного упражнения с сохранением второго и самого курса. |
| **Профиль** | Обновление имени и повтор загрузки или сохранения после ошибки. |

Для проверки восстановления Playwright один раз возвращает HTTP 500 вместо ответа API. Повторный запрос идёт на реальный сервер. Список сценариев доступен в [отчёте Allure](https://barbaron86.github.io/autotest-e2e/). [Исходники E2E](tests/e2e/) · [Unit-тесты инфраструктуры](tests/unit/)

## 🧩 Архитектура

```mermaid
flowchart TD
    Tests["Тесты pytest"] --> Fixtures["Фикстуры"]
    Tests --> Pages["Page Objects"]
    Pages --> Components["Компоненты"]
    Components --> Elements["Действия и проверки элементов"]
    Elements --> Browser["Playwright и браузер с React"]
    Browser --> Nginx["Nginx · порт 3000"]
    Nginx --> App["FastAPI"]
    Fixtures --> Clients["Доменные HTTPX-клиенты"]
    Tests --> Clients
    Clients -->|Прямой запрос на порт 8000| App
    App --> Storage["SQLite и загруженные файлы"]
    Tests --> Assertions["Ассерты и модели Pydantic"]
    Assertions -.-> Reports["Allure и Loguru"]
```

Тест управляет интерфейсом через Page Object. После клика React отправляет
запрос через Nginx. Page Object может поймать этот ответ через
`expect_response()`. Когда тест вызывает `courses_client` или другой API-клиент,
HTTPX отправляет новый запрос напрямую к FastAPI.

### Как проходит создание курса через UI

```mermaid
sequenceDiagram
    participant T as pytest
    participant B as Браузер
    participant A as FastAPI
    Note over T,A: Фикстуры создали аккаунт и открыли отдельные сессии браузера и HTTPX
    T->>B: Заполнить форму, выбрать обложку и нажать Create course
    B->>A: POST /api/v1/files через Nginx
    A-->>B: UUID файла
    B->>A: POST /api/v1/courses с previewFileId через Nginx
    A-->>B: UUID и поля курса
    T->>A: HTTPX GET /api/v1/courses/{id}
    A-->>T: Сохранённые поля
    T->>A: HTTPX GET /api/v1/files/{id}/content
    A-->>T: Байты обложки
    T->>B: Обновить страницу и сверить редактор
    T->>A: Фикстуры удаляют тестовые данные через HTTPX
```

### Архитектурные решения

- **Отдельные сессии.** HTTPX и Playwright входят в один тестовый аккаунт отдельно
  и хранят cookies каждый у себя. Выход в браузере оставляет доступ для
  API-проверок и очистки.
- **Независимое чтение.** После изменения через UI отдельный GET через HTTPX
  подтверждает состояние сервера. Значения для сравнения берутся из входных
  данных сценария.
- **Подготовка и очистка.** Фикстуры регистрируют созданные ресурсы. При очистке
  сначала удаляются курсы, затем оставшиеся файлы и аккаунт. Уже удалённый
  ресурс может вернуть 404.
- **Подмены браузерных запросов.** Фикстура `api_mock` даёт [`ApiMock`](tools/routing.py) для текущей страницы.
  Методы `fulfill()`, `modify()` и `abort()` сопоставляют запрос по методу и URL.
  По умолчанию `times=1`, поэтому повтор в сценариях восстановления уходит на сервер.
  При `times=None` подмена действует до снятия или закрытия страницы.
  Шаг регистрации в Allure показывает маршрут и лимит.
- **Устойчивые локаторы.** Элементы используют `data-testid`. Повторяющиеся
  карточки и редакторы упражнений выбираются по UUID.

| Имя в тесте | Что означает |
| --- | --- |
| `course_data` | Сгенерированные значения для формы курса |
| `expected` | Что браузер должен отправить в POST |
| `course_creation.request_body` | Что браузер отправил в POST |
| `course_id`, `file_id` | UUID для чтения именно этого курса и обложки через API |
| `*_response` | Исходный ответ HTTPX или Playwright со статусом и телом |
| `*_response_data` | Данные, разобранные из тела ответа, обычно модель Pydantic |

## 📁 Структура проекта

```text
autotest-e2e/
├── clients/                           # Доменные API-клиенты, транспорт HTTPX и схемы Pydantic
├── pages/                             # Навигация, действия на страницах и ожидание ответов
├── components/                        # Формы, карточки, диалоги и навигация
├── elements/                          # Локаторы, действия и проверки Playwright
├── fixtures/                          # Подготовка данных, сессии, перехват и очистка
├── testdata/                          # Фабрики данных и файлы обложек
├── tests/
│   ├── e2e/
│   │   ├── authentication/            # Регистрация, вход и восстановление после ошибки входа
│   │   ├── courses/                   # Курсы, обложки, упражнения и повтор загрузки списка
│   │   └── users/                     # Редактирование профиля и восстановление после ошибок
│   └── unit/                          # Изолированные проверки инфраструктуры
├── tools/
│   ├── assertions/                    # Предметные проверки и функции сравнения
│   ├── allure/                        # Браузерные артефакты, логи тестов и данные окружения
│   ├── http/
│   │   └── curl.py                    # Генерация cURL из запросов HTTPX
│   ├── error_messages.py              # Сообщения backend и сетевых подмен
│   ├── routes.py                      # Маршруты UI и префиксы ресурсов API
│   └── routing.py                     # ApiMock для перехвата запросов Playwright
├── .github/
│   ├── workflows/
│   │   └── ci.yml                     # Проверки, прогоны тестов и публикация отчёта
│   └── scripts/
│       └── generate-allure-report.sh  # Генерация отчёта Allure и сохранение истории
├── .env.example                       # Адреса UI и API и таймаут HTTP
├── config.py                          # Типизированные настройки
├── conftest.py                        # Плагины и хуки pytest
├── pyproject.toml                     # Зависимости и настройки инструментов
└── poetry.lock                        # Зафиксированные версии зависимостей
```

## ▶️ Запуск тестов

```sh
# Все E2E
poetry run pytest tests/e2e -m e2e --browser chromium

# Курсы, обложки и упражнения
poetry run pytest tests/e2e -m courses --browser chromium

# Четыре сценария восстановления после HTTP 500
poetry run pytest tests/e2e -k recovery --browser chromium

# Один тест
poetry run pytest tests/e2e/courses/test_course_creation.py --browser chromium
```

По умолчанию pytest исключает маркер `unit`. Проверки инфраструктуры
запускаются отдельно без стенда, браузера и отчёта Allure.

```sh
poetry run pytest tests/unit -m unit --noconftest --disable-plugin-autoload
```

## 📊 Отчёты

После запуска E2E с `--alluredir=allure-results` можно открыть локальный отчёт.
Для первой команды нужны Allure CLI и Java.

```sh
allure serve allure-results
poetry run playwright show-trace "test-results/<test-directory>/trace.zip"
```

Во вкладке **Suites** тесты сгруппированы по типу, фиче и экрану.
В **Behaviors** они сгруппированы по продукту и фиче.

- **Playwright Trace** сохраняется в `test-results/` для каждого браузерного E2E.
  Для одного контекста это `trace.zip`, для нескольких — `trace-1.zip` и далее.
- **Скриншоты и видео** сохраняются при падении по настройкам проекта.
- **Test log** содержит сообщения текущего теста. Вложение **cURL command** создаётся
  для HTTPX-запросов и содержит заголовки и доступное текстовое тело.
- При запуске с Allure браузерные артефакты появляются во вложениях сценария.
  ZIP с Trace прикладывается без изменений.

Исходные вложения Trace и cURL могут содержать тестовые пароли и cookies.
Проверяйте их перед публикацией.

## 🔍 Качество кода и CI/CD

```sh
poetry check --lock --strict
poetry run ruff format --check .
poetry run ruff check .
poetry run mypy .
```

| Job | Что делает |
| --- | --- |
| `checks` | Ruff, mypy и unit-тесты на PR в `main`, при push в `main` и при ручном запуске. |
| `tests` | После `checks` поднимает зафиксированную ревизию стенда, ждёт готовности сервисов, запускает E2E в Chromium и удаляет контейнеры и тома прогона. Запускается при push в `main` и вручную с этой ветки. |
| `reports` | При наличии результатов публикует Allure из `main` через GitHub Pages, в том числе после падения тестов. Ветка `gh-pages` хранит историю. На сайте доступны HTML-отчёты для 20 записей тренда максимум. |

Артефакт `e2e-diagnostics-*` хранится 14 дней. В него входят Allure-результаты,
JUnit XML и браузерные артефакты. Если job завершился ошибкой после начала
запуска стенда, CI также собирает логи Compose.

Для доступа CI к стенду настройте окружение GitHub `qa-course-e2e` для ветки
`main` и добавьте секрет `QA_COURSE_APP_TOKEN` с правом `Contents: Read-only`
к `qa-course-app`. Для Pages выберите **GitHub Actions** в качестве источника.
Ревизию стенда меняйте в шаге **Checkout QA Course App**. [Workflow](.github/workflows/ci.yml)
