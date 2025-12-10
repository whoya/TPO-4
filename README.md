# Вариант 8: Мокирование внешней аутентификации (OAuth2 / JWT)

## Контекст

Веб-сервис проверяет JWT-токены, обращаясь к внешнему Identity Provider (IdP).
Такие вызовы медленные, требуют сети, секретов и нестабильны в тестах.
В юнит-тестах мы изолируем `AuthMiddleware` от реального IdP с помощью
`unittest.mock.Mock`.

## Что тестируем

Точка входа: `AuthMiddleware.handle_request(token)`.

Сценарии:

1. **Валидный токен**  
   `AuthClient.validate()` возвращает `dict` с данными пользователя →  
   `handle_request()` возвращает `{"status": "authorized", "user": {...}}`.

2. **Невалидный токен**  
   `AuthClient.validate()` выбрасывает `PermissionError("Invalid token")` →  
   `handle_request()` возвращает `{"status": "unauthorized"}`.

3. **Просроченный токен**  
   `AuthClient.validate()` выбрасывает `PermissionError("Token expired")` →  
   `handle_request()` возвращает `{"status": "unauthorized"}`.

4. **Ошибка сети / таймаут IdP (опционально)**  
   `AuthClient.validate()` выбрасывает `ConnectionError` или `TimeoutError` →  
   `handle_request()` всё равно возвращает `{"status": "unauthorized"}`  
   (отказ по умолчанию, без сетевых зависимостей).

Во всех тестах дополнительно проверяется, что
`validate()` был вызван **ровно один раз** и именно с тем токеном, который мы
передавали в `handle_request()` (через `assert_called_once_with`). :contentReference[oaicite:3]{index=3}

## Инструменты

- Python 3.10+  
- `pytest` — фреймворк тестирования :contentReference[oaicite:4]{index=4}  
- стандартная библиотека `unittest.mock` для мокирования внешнего клиента IdP :contentReference[oaicite:5]{index=5}

## Установка и запуск тестов

```bash
# создать и активировать виртуальное окружение (пример для macOS)
python3 -m venv .venv
source .venv/bin/activate

# установить зависимости
pip install -r requirements.txt

# запустить тесты
pytest -v

