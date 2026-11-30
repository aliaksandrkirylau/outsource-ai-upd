# Python backend: conventions block

For `kb/repos/<repo>.md` of a Python repository: each section of the block goes under the section of the same name there (`Testing` under `Conventions`), minus what the team's own rules already settle. How to apply it: `README.md` in this folder. The notes outside the two markers are for you.

The block names no task ID, no agent and no AI tooling. Lines marked (default) are a matter of taste: change them to what the team does, in the copy.

Toolchain assumed: uv (environment and dependencies), ruff (lint and format), mypy (types), pytest (tests), all configured in `pyproject.toml`. Python 3.10 or newer.

<!-- BEGIN: the block for kb/repos/<repo>.md -->

## Layout

Match what the repository already has. For a new one (default): a `src/` layout with one package per feature.

| Path | What |
|---|---|
| `pyproject.toml`, `uv.lock` | Project, dependencies and the configuration of ruff, mypy and pytest. The lock file is committed |
| `src/<package>/main.py` | Entry point of the application or the command line |
| `src/<package>/core/` | `config.py` (settings from the environment), `logging.py`, `db.py` (engine and session), `exceptions.py` (the project's base exception and its subclasses) |
| `src/<package>/<feature>/` | `api.py` (route handlers or views), `service.py` (business logic), `repository.py` (data access, only with a database), `schemas.py` (request and response models), `models.py` (ORM models or domain entities) |
| `tests/` | Mirrors `src/`. `conftest.py` holds shared fixtures (database session, client), `factories.py` the builders of test data |

A Django project maps a feature onto an app (`models.py`, `views.py`, `serializers.py`, `urls.py`). The layering below holds whatever the file names are.

## Commands

| Command | What it does |
|---|---|
| `uv sync` | Install the locked dependencies into `.venv`. First run, after a pull that changed `uv.lock`, and once in every new checkout |
| `uv add <package>` | Add a dependency (it updates `pyproject.toml` and `uv.lock`). Never install into the environment by hand |
| `uv run ruff check .` | Lint. `--fix` applies the safe fixes; `--select I --fix` sorts imports only |
| `uv run ruff format --check .` | Format check. `uv run ruff format .` applies it |
| `uv run mypy .` | Type check with the strictness set in `pyproject.toml` |
| `uv run pytest` | Unit and integration tests |
| `uv run pytest <file>::<test> -xvs` | One test, stop at the first failure, show output. `--lf` reruns the last failures, `-k <word>` selects by name, `--log-cli-level=DEBUG` shows the logs, `--cov` reports coverage |
| `uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run pytest` | Every check; must pass before work is called done |

## Conventions

Layering:
- A handler calls a service, a service calls a repository. Never the other way round. Shared utilities may be used from any layer.
- Handlers stay thin: validate the input through the schema, call the service, return the result. No business rule and no query in a handler.
- Several related writes are one transaction, opened by the service. A single write or a read needs none of its own.

Typing:
- Type hints on every public function, method and module constant; the return type is always written, `-> None` included.
- No bare `Any`: use the precise type, a `Protocol`, a `TypeVar`, or `object` with narrowing.
- `X | None`, not `Optional[X]`. Narrow before use (`if x is not None:`).
- A `# type: ignore` is narrow and explained: `# type: ignore[arg-type]  # reason`.
- Structured data is a `@dataclass`, or a Pydantic model where validation or serialisation is needed, not a loose dict.

Errors:
- Raise the project's own exceptions (subclasses of one base, for example `NotFoundError`, `ConflictError`).
- Catch the narrowest type that applies. Never a bare `except:`, never an exception swallowed with `pass`.
- Inside the code an exception travels up. Only the boundary (an API handler, a command line entry point) catches it and turns it into a structured error response.
- `raise NewError(...) from err` keeps the cause.
- Error body of the API (default): `status_code`, `message`, `error`, `error_code`, and `details` as a list of `field` and `message`.

Logging:
- The `logging` module, never `print`. An error is logged with its context: which operation, which input.

Configuration and secrets:
- Settings come from the environment and are read in one module (`core/config.py`); the rest of the code takes them from there.
- No secret in the code or in the repository. `.env` is git-ignored, with an example file beside it that holds the names only.
- A feature switch is a setting, not a constant in the code.

Database (where SQLAlchemy 2.0 and Pydantic 2 are used):
- Models use `Mapped[T]` with `mapped_column(...)`, not bare class attributes.
- A repository receives the session; it does not create one. Queries are built with the query API or bound parameters, never by joining strings.
- A response model that is filled from an ORM object sets `model_config = ConfigDict(from_attributes=True)`.

API (default, REST):
- Resources are plural nouns (`/users`, `/users/{id}`, `/users/{id}/posts`). An action that is not create, read, update or delete is a `POST` on a verb under the resource (`/orders/{id}/cancel`).
- `GET` 200, `POST` 201, `PUT` and `PATCH` 200, `DELETE` 204.
- Input is validated at the boundary by the request schema, with bounds (lengths, ranges, a maximum page size). A response schema lists its fields, so a field such as a password hash is never serialised.

Naming and imports:
- PEP 8. Booleans start with `is_`, `has_`, `can_` or `should_`. Package names are short and lowercase. Internal names take one leading underscore.
- Absolute imports across packages, relative ones only inside a package. No wildcard import. An import cycle is removed by refactoring.
- Line length and layout belong to `ruff format` (88 by default). Never format by hand against it.

Shape of the code (default, a review note and not a gate, since no tool checks it):
- One responsibility per module. A function of about 30 lines and a module of about 300 are the point to split.
- Early returns over nested conditions. Composition over inheritance.

## Testing

- Files `test_*.py`; functions `test_<behaviour>_when_<condition>`.
- Arrange, act, assert in every test. One concept per test.
- Setup lives in fixtures; cases that differ only in data use `@pytest.mark.parametrize`.
- No test depends on another: each builds its own state and passes when it is run alone.
- Assert on behaviour and output, not on private internals.
- A service is tested with its repository mocked (`AsyncMock` for async code, with `assert_awaited_once_with`). A repository is tested against a real database session from a fixture whose transaction is rolled back. An endpoint is tested through the framework's test client.
- Async tests need a runner: `asyncio_mode = "auto"` under `[tool.pytest.ini_options]`, or explicit markers.
- Test data comes from builders with overridable defaults (`make_user(**overrides)`), not from copies of the same literal.

## Known traps

One line each: the symptom, the real cause, how to check. Add a trap when one bites.

- Async tests are skipped with a warning, or fail as "not natively supported": no async runner is configured. Check `asyncio_mode` in `pyproject.toml`.
- A list or dict argument keeps values between calls: a mutable default (`def f(x=[])`). Use `None` and create it in the body.
- ruff `B008` on a FastAPI signature: `Depends(...)` and `Query(...)` as defaults are the intended form. List them under the `extend-immutable-calls` setting of flake8-bugbear; do not switch the rule off.
- ruff `B904`: a `raise` inside `except` without `from`.
- mypy "Item None of X | None has no attribute": the optional was not narrowed first.
- mypy "Need type annotation": an empty collection; annotate it (`items: list[str] = []`).
- mypy "Returning Any from function declared to return T": a value from an untyped call leaks; give it a type, or a cast with a comment.
- A Pydantic 2 response fails on an ORM object: `from_attributes` is not set.
- Django models give false mypy errors: `django-stubs` and its mypy plugin are not configured.
- FastAPI does not inject a dependency: the provider is not importable or returns another type than the parameter names.
- A check "passes" because it looked at nothing: run it on the paths of the change (`uv run mypy src tests`) and read the count of files or tests in the output.
- Tests fail in a fresh checkout or a second working tree: it has no environment of its own. Run `uv sync` there.

<!-- END: the block for kb/repos/<repo>.md -->

## Left open by the pack

Fill these from the repository; the pack has no opinion on them.

| Topic | Where it goes in `kb/repos/<repo>.md` |
|---|---|
| How the service starts and stops locally, seed data, local addresses | §Commands |
| Web framework and ORM. The layering holds for FastAPI, Flask and Django; the database and trap lines above apply only where that library is used: delete the others | §Facts (`Language and runtime`, `Package and build tool`) |
| The migration tool and how a schema change is made and rolled back | §Conventions |
| Authentication and authorisation | §Conventions, from the repository's own rules |
| End-to-end and browser tests | §Commands: drop the row for a backend without a user interface |
