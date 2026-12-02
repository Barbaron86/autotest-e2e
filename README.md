# E2E Test Automation Framework

[Русский](README.ru.md)

[![CI](https://github.com/Barbaron86/autotest-e2e/actions/workflows/ci.yml/badge.svg)](https://github.com/Barbaron86/autotest-e2e/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![Playwright](https://img.shields.io/badge/Playwright-Browser%20Automation-brightgreen)
![HTTPX](https://img.shields.io/badge/HTTPX-API%20Automation-1F2D3D)
![Pytest](https://img.shields.io/badge/Pytest-Test%20Runner-0A9EDC)
![Allure](https://img.shields.io/badge/Allure-Reporting-orange)

UI and API test automation for **QA Course App**, built with **Python**, **Playwright**, **HTTPX** and **pytest**. Tests perform user actions in a real browser and read the API independently to verify saved data. Fixtures prepare unique accounts and resources, then remove them after each test.

The test environment combines the React UI and FastAPI course applications by Nikita Filonov. [QA Course App](https://github.com/Barbaron86/qa-course-app)

[Allure Report](https://barbaron86.github.io/autotest-e2e/) · [GitHub Actions](https://github.com/Barbaron86/autotest-e2e/actions)

## 📑 Contents

[Quick Start](#-quick-start) · [Tech Stack](#-tech-stack) · [Test Scenarios](#-test-scenarios) ·
[Architecture](#-architecture) · [Project Structure](#-project-structure) · [Running Tests](#-running-tests) ·
[Reports](#-reports) · [Code Quality & CI/CD](#-code-quality--cicd)

## 🚀 Quick Start

Local E2E runs require access to the private `qa-course-app` repository. Anyone can inspect the published report and [run the unit tests](#-running-tests) without the application. [Allure Report](https://barbaron86.github.io/autotest-e2e/)

You need **Python 3.12+**, **Poetry 2.x**, and **Docker with Compose v2** running Linux containers.

1. Clone `qa-course-app` using a GitHub account with access. Start the application from that checkout.

   ```sh
   docker compose up -d --build --wait
   ```

2. Install dependencies and Chromium from `autotest-e2e`.

   ```sh
   poetry install
   poetry run playwright install chromium
   ```

3. Run the E2E suite with Allure results from the same directory.

   ```sh
   poetry run pytest tests/e2e -m e2e --browser chromium --alluredir=allure-results
   ```

The UI is available at [http://127.0.0.1:3000](http://127.0.0.1:3000) and Swagger at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Tests create their own accounts. For manual exploration, register through the UI.

Copy [`.env.example`](.env.example) to `.env` when using different addresses or timeouts.

| Setting | Default | Used by |
|---|---|---|
| `UI_BASE_URL` | `http://127.0.0.1:3000` | Browser navigation and browser API login |
| `API_BASE_URL` | `http://127.0.0.1:8000` | HTTPX clients, which use routes starting with `/api/v1` |
| `API_TIMEOUT` | `100` seconds | HTTPX and browser API login |

The application must trust both configured origins in `AUTH_TRUSTED_ORIGINS`. To stop it and keep its data, run `docker compose down` from `qa-course-app`.

## 🧰 Tech Stack

| Tool | Role in the project |
| :--- | :--- |
| **Python 3.12+** | Language for the framework and tests. CI uses Python 3.12. |
| **Playwright / pytest-playwright** | Browser actions, automatic waits, request interception, and browser fixtures and artifacts. |
| **HTTPX** | API setup and verification, cleanup, and separate cookie sessions. |
| **pytest** | Test execution, fixtures and selection by markers. |
| **Pydantic** | Request and response models and data validation. |
| **Pydantic Settings** | Configuration from environment variables and `.env`. |
| **Faker** | Generation of test accounts and business data. |
| **Allure / allure-pytest** | Report hierarchy, steps and attachments such as Trace and cURL. |
| **Loguru** | Per-test HTTP and assertion logs. |
| **Poetry** | Dependency resolution and virtual environment management. |
| **Ruff** | Formatting and linting. |
| **mypy** | Static type checking. |
| **Docker Compose** | Local test application with React/Nginx, FastAPI and SQLite. |
| **GitHub Actions** | Quality checks, test runs and report publication. |

[Dependencies and tool configuration](pyproject.toml) · [Locked versions](poetry.lock)

## 🧪 Test Scenarios

| Area | Covered workflows |
| :--- | :--- |
| **Authentication** | Registration, logout, login to the same account and retry after a login error. |
| **Courses** | Creation with a cover, display of API-created courses, editing, cover replacement, cascade deletion and retry after a list error. |
| **Exercises** | Saving an exercise separately from course details and deleting one exercise while preserving the other and the course. |
| **Profile** | Updating the first name and retrying profile loading or saving after an error. |

Recovery tests intercept one matching browser request with HTTP 500 and let the retry reach the real API. The full list of scenarios is available in the [Allure report](https://barbaron86.github.io/autotest-e2e/). [Test sources](tests/e2e/) · [Infrastructure unit tests](tests/unit/)

## 🧩 Architecture

```mermaid
flowchart TD
    Tests["pytest tests"] --> Fixtures["Fixtures"]
    Tests --> Pages["Page Objects"]
    Pages --> Components["UI components"]
    Components --> Elements["Element actions and checks"]
    Elements --> Browser["Playwright and the React UI"]
    Browser --> Nginx["Nginx · port 3000"]
    Nginx --> App["FastAPI"]
    Fixtures --> Clients["Domain HTTPX clients"]
    Tests --> Clients
    Clients -->|Direct request to port 8000| App
    App --> Storage["SQLite and uploaded files"]
    Tests --> Assertions["Assertions and Pydantic models"]
    Assertions -.-> Reports["Allure and Loguru"]
```

A test drives the UI through Page Objects. React sends requests via Nginx after a click, and the Page Object can capture the response with `expect_response()`. When the test calls `courses_client`, HTTPX sends a separate request to FastAPI.

### Creating a course through the UI

```mermaid
sequenceDiagram
    participant T as pytest
    participant B as Browser
    participant A as FastAPI
    Note over T,A: Fixtures create the account and log in separately with Playwright and HTTPX
    T->>B: Fill the form, choose a cover and click Create course
    B->>A: POST /api/v1/files via Nginx
    A-->>B: File UUID
    B->>A: POST /api/v1/courses with previewFileId via Nginx
    A-->>B: Course UUID and fields
    T->>A: HTTPX GET /api/v1/courses/{id}
    A-->>T: Saved fields
    T->>A: HTTPX GET /api/v1/files/{id}/content
    A-->>T: Cover bytes
    T->>B: Reload the page and check the editor
    T->>A: Fixtures clean up test data through HTTPX
```

### Design Decisions

- **Independent sessions.** HTTPX and Playwright log in separately as the same per-test user. Browser logout leaves the API session available for verification and cleanup.
- **Explicit lifecycle.** Fixtures register owned resources as they are created. Cleanup removes courses before remaining files and the account. An already deleted resource may return 404.
- **Independent expectations.** Generated input supplies expected values. API reads and page reloads verify actual persisted state.
- **Browser request interception.** The `api_mock` fixture exposes [`ApiMock`](tools/routing.py) for the current page. Use `fulfill()`, `modify()` or `abort()` to match a method and URL. The default `times=1` lets recovery tests retry against the real backend. Use `times=None` to keep the mock active until removal or page close. The Allure registration step shows the target and limit.
- **Stable UI selection.** Elements use `data-testid`. Repeated cards and exercise editors are selected by their resource UUID.

| Name in a test | Meaning |
|---|---|
| `course_data` | Generated values for the course form |
| `expected` | What the browser is expected to send in the POST |
| `course_creation.request_body` | What the browser actually sent in the POST |
| `course_id`, `file_id` | UUIDs used to read the exact course and cover through the API |
| `*_response` | Raw HTTPX or Playwright response with status and body |
| `*_response_data` | Data parsed from the response body, usually a Pydantic model |

## 📁 Project Structure

```text
autotest-e2e/
├── clients/                           # Domain API clients, HTTPX transport and Pydantic schemas
├── pages/                             # Navigation, page actions and browser response waits
├── components/                        # Forms, cards, dialogs and navigation
├── elements/                          # Locators, actions and Playwright checks
├── fixtures/                          # Test data setup, sessions, routing and cleanup
├── testdata/                          # Data factories and cover images
├── tests/
│   ├── e2e/
│   │   ├── authentication/            # Registration, login and login recovery
│   │   ├── courses/                   # Courses, covers, exercises and list recovery
│   │   └── users/                     # Profile editing and recovery
│   └── unit/                          # Isolated infrastructure checks
├── tools/
│   ├── assertions/                    # Business checks and comparison helpers
│   ├── allure/                        # Browser artifacts, test logs and environment metadata
│   ├── http/
│   │   └── curl.py                    # cURL generation from HTTPX requests
│   ├── error_messages.py              # Backend and mocked error messages
│   ├── routes.py                      # UI routes and API resource prefixes
│   └── routing.py                     # ApiMock for Playwright request interception
├── .github/
│   ├── workflows/
│   │   └── ci.yml                     # Checks, test runs and report publication
│   └── scripts/
│       └── generate-allure-report.sh  # Allure report generation and history
├── .env.example                       # UI and API addresses and HTTP timeout
├── config.py                          # Typed settings
├── conftest.py                        # pytest plugins and hooks
├── pyproject.toml                     # Dependencies and tool settings
└── poetry.lock                        # Resolved dependency versions
```

## ▶️ Running Tests

Run these commands from the test repository.

```sh
# All E2E tests
poetry run pytest tests/e2e -m e2e --browser chromium

# Courses, covers and exercises
poetry run pytest tests/e2e -m courses --browser chromium

# Four recovery scenarios after HTTP 500
poetry run pytest tests/e2e -k recovery --browser chromium

# One test
poetry run pytest tests/e2e/courses/test_course_creation.py --browser chromium
```

<a name="unit-тесты-инфраструктуры"></a>

The default pytest selection excludes the `unit` marker. Run infrastructure checks separately without the application, browser or Allure output.

```sh
poetry run pytest tests/unit -m unit --noconftest --disable-plugin-autoload
```

## 📊 Reports

Create and open a local Allure report after a run with `--alluredir=allure-results`. Local report generation requires Allure Commandline and Java.

```sh
allure serve allure-results
poetry run playwright show-trace "test-results/<test-directory>/trace.zip"
```

Allure groups tests in **Suites** by test type, feature and screen. **Behaviors** groups them by product and feature.

- **Playwright Trace** is saved in `test-results/` for each browser E2E. A single context produces `trace.zip`. Multiple contexts produce `trace-1.zip`, `trace-2.zip` and so on.
- **Screenshots and videos** are kept on failure by default.
- **Test log** holds per-test Loguru records. HTTPX requests include a **cURL command** attachment with the original headers and available text body.
- When Allure is enabled, it attaches the browser artifacts and keeps the Trace ZIP unchanged.

Original Trace and cURL attachments can contain test passwords and cookies. Review them before sharing.

## 🔍 Code Quality & CI/CD

```sh
poetry check --lock --strict
poetry run ruff format --check .
poetry run ruff check .
poetry run mypy .
```

| Job | What it does |
| --- | --- |
| `checks` | Runs Ruff, mypy and unit tests on pull requests to `main`, pushes to `main` and manual runs. |
| `tests` | After `checks`, starts a pinned application revision, waits for health checks, runs Chromium E2E and removes the run's containers and volumes. Runs on pushes to `main` and manual runs from `main`. |
| `reports` | Publishes Allure from `main` when results are available, including failed runs. The `gh-pages` branch stores history. The site keeps HTML reports for up to 20 trend entries. |

The `e2e-diagnostics-*` artifact is retained for 14 days. It includes Allure results, JUnit XML and Playwright artifacts. If the job fails after the application startup step has begun, CI also collects Compose logs.

For CI access to the private app, create the `qa-course-e2e` GitHub environment, allow `main`, and add `QA_COURSE_APP_TOKEN` with `Contents: Read-only` access to `qa-course-app`. Set the Pages source to **GitHub Actions**. Change the application revision in the **Checkout QA Course App** step. [Workflow](.github/workflows/ci.yml)
