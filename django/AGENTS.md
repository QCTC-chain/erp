# Repository Guidelines

## Project Structure & Module Organization

This is a Django 3.2 / Django REST Framework backend. Entry points live in `manage.py` and `project/`, with runtime settings in `project/settings.py` and deployment configuration in `configs/`. Business modules are Django apps under `apps/` (`goods`, `purchase`, `sales`, `stock_in`, `stock_out`, `finance`, etc.). Each app follows the same pattern: `models.py`, `serializers.py`, `views.py`, `filters.py`, `permissions.py`, `schemas.py`, `urls.py`, and `tests.py`. Shared API helpers live in `extensions/`. OpenAPI routes live in `openapi/`. Utility scripts are in `scripts/` and `tools/`.

## Build, Test, and Development Commands

- `python -m venv venv && source venv/bin/activate`: create and enter a local virtual environment.
- `pip install -r requirements.txt`: install pinned runtime dependencies.
- `python manage.py migrate`: apply database migrations.
- `python manage.py runserver 0.0.0.0:8000`: run the local development server.
- `python manage.py test`: run the Django test suite.
- `python manage.py test apps.goods`: run tests for one app.
- `python manage.py spectacular --file schema.yml`: generate the OpenAPI schema when API contracts change.

For container startup, `start.sh` waits for MySQL and launches uWSGI with `configs/uwsgi.ini`.

## Coding Style & Naming Conventions

Use Python 3.9-compatible code and 4-space indentation. Follow the existing Django app structure, and keep model, serializer, filter, permission, and viewset logic in their dedicated files. Use `snake_case` for functions, fields, and modules; `PascalCase` for models, serializers, filters, permissions, and viewsets. Prefer DRF serializers and shared helpers from `extensions/` over ad hoc response or authentication logic. `autopep8` is available for formatting.

## Testing Guidelines

Tests use Django's built-in test runner. Add tests in the relevant app's `tests.py`, or split into a `tests/` package if a module grows large. Name test methods with `test_` and focus on API behavior, permissions, filtering, and model side effects. Run `python manage.py test` before submitting changes; use app-specific test commands while iterating.

## Commit & Pull Request Guidelines

Recent commits use short prefixes such as `fix:`, `chore:`, and `jenkins:` followed by a concise Chinese description, for example `fix:登录成功不提示`. Keep commits focused and imperative. Pull requests should include a brief summary, affected apps or endpoints, database migration notes, test results, and screenshots or sample API responses when behavior changes.

## Security & Configuration Tips

Do not commit production secrets, database credentials, generated media, or logs. Keep environment-specific values in `configs/django.py` or deployment configuration. Be careful with CORS, authentication, and permission changes because they affect every DRF endpoint.
