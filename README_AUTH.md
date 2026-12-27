# Authentication

Модуль регистрации, аутентификации и авторизации
пользователей сервиса прогнозирования ключевой ставки ЦБ.

## Стек

- FastAPI
- PostgreSQL
- SQLAlchemy (sync)
- Psycopg
- Alembic
- Pydantic
- JWT (PyJWT)
- Argon2id (pwdlib)
- Pytest

## API

| Метод | Эндпоинт | Назначение |
|---|---|---|
| POST | /auth/register | Регистрация пользователя |
| POST | /auth/login | Вход и получение JWT |
| GET | /auth/me | Получение текущего пользователя |

Пароли хранятся в виде хешей Argon2id.
Для защищённых эндпоинтов используется JWT Bearer Token.
Срок действия токена по умолчанию — 30 минут.

При входе email передаётся в поле username
формы OAuth2PasswordRequestForm.

## Запуск

1. Установить зависимости:

   ```bash
   uv sync
   ```

2. Создать файл .env на основе .env.example.
   Указать URL PostgreSQL и собственный секретный JWT-ключ.

3. Запустить PostgreSQL и создать базу данных key_rate.

4. Применить миграции:

   ```bash
   uv run alembic upgrade head
   ```

5. Запустить сервер:

   ```bash
   uv run uvicorn app.main:app --reload
   ```

Swagger UI: http://127.0.0.1:8000/docs

## Защита других эндпоинтов

Для проверки авторизации используется зависимость CurrentUser.

```python
from app.dependencies import CurrentUser

@router.get("/protected")
async def protected_route(user: CurrentUser):
    return {"user_id": user.id}
```

Зависимость проверяет JWT и получает пользователя из БД.
При отсутствии или недействительности токена возвращается 401.

## Тестирование

Для тестов необходима отдельная база key_rate_test
с применёнными миграциями.

Не использовать основную базу для тестирования:
тестовые фикстуры очищают таблицу пользователей.

```bash
uv run python -m pytest tests/test_auth.py -v
```

Результат локального тестирования: 8 passed.