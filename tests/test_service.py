# TPO-3/tests/test_service.py

from typing import Tuple
from unittest.mock import Mock

from service import AuthMiddleware, AuthClient

"""
Общая стратегия мокирования
---------------------------

* Тестируем только AuthMiddleware.handle_request().
* Внешняя зависимость AuthClient:
  - ходит в IdP по сети;
  - может быть медленной/нестабильной;
  - требует секретов (client_id / client_secret).
  В юнит-тестах это всё не нужно, поэтому AuthClient мы заменяем
  на unittest.mock.Mock.

* Мокируем именно уровень интеграции (AuthClient.validate),
  а не внутреннюю реализацию HTTP-клиента. Это устойчиво к
  рефакторингу: пока контракт validate(token) -> dict / исключение
  сохраняется, тесты не ломаются.

Плюсы:
  - тесты быстрые, детерминированные, не требуют сети;
  - легко эмулировать разные ветки: валидный токен, невалидный,
    просроченный, ошибка сети.

Минусы:
  - мы не проверяем реальное взаимодействие с IdP;
  - возможны «зелёные, но бесполезные» тесты, если контракт с IdP
    изменится, а моки останутся прежними.

Альтернативы:
  - фейковая реализация AuthClient (in-memory fake) с тем же интерфейсом;
  - интеграционные тесты с реальным IdP или его «песочницей»;
  - запуск тестового IdP в Docker / Testcontainers.
"""


def make_middleware_with_mock() -> Tuple[AuthMiddleware, Mock]:
    """
    Вспомогательная фабрика:
    создаём Mock со spec=AuthClient, чтобы ловить опечатки
    в именах методов (Mock не позволит вызвать несуществующий атрибут). :contentReference[oaicite:0]{index=0}
    """
    auth_mock: Mock = Mock(spec=AuthClient)
    middleware = AuthMiddleware(auth_mock)
    return middleware, auth_mock


def test_authorized_valid_token():
    """
    Позитивный сценарий:
    - validate() успешно возвращает UserPrincipal (dict);
    - middleware отвечает 'authorized';
    - validate() вызывается ровно один раз с переданным токеном.
    """
    middleware, auth_mock = make_middleware_with_mock()

    # Настраиваем мок:
    # вместо реального HTTP-запроса validate() сразу отдаёт dict
    auth_mock.validate.return_value = {"user_id": "usr_42", "role": "admin"}

    token = "valid_token"
    result = middleware.handle_request(token)

    assert result == {
        "status": "authorized",
        "user": {"user_id": "usr_42", "role": "admin"},
    }

    # Проверяем, что validate() был вызван ровно один раз
    # и именно с этим токеном. assert_called_once_with одновременно
    # проверяет и количество вызовов, и аргументы. :contentReference[oaicite:1]{index=1}
    auth_mock.validate.assert_called_once_with(token)


def test_unauthorized_invalid_token():
    """
    Негативный сценарий: невалидный токен.

    Стратегия мокирования:
    - вместо реальной валидации мы заставляем validate()
      выбросить PermissionError;
    - middleware должен перехватить исключение и вернуть
      status='unauthorized'.
    """
    middleware, auth_mock = make_middleware_with_mock()

    auth_mock.validate.side_effect = PermissionError("Invalid token")

    token = "bad_token"
    result = middleware.handle_request(token)

    assert result == {"status": "unauthorized"}
    auth_mock.validate.assert_called_once_with(token)


def test_unauthorized_expired_token():
    """
    Негативный сценарий: просроченный токен.

    Для middleware просроченный токен = невалидный токен:
    - validate() выбрасывает PermissionError с другим сообщением;
    - middleware по-прежнему отвечает 'unauthorized'.
    """
    middleware, auth_mock = make_middleware_with_mock()

    auth_mock.validate.side_effect = PermissionError("Token expired")

    token = "expired_token"
    result = middleware.handle_request(token)

    assert result == {"status": "unauthorized"}
    auth_mock.validate.assert_called_once_with(token)


def test_unauthorized_on_network_error():
    """
    Дополнительный негативный сценарий: ошибка сети / таймаут IdP.

    Для изоляции security-логики считаем любую ошибку IdP
    поводом отказать в доступе:
    - validate() выбрасывает ConnectionError;
    - middleware должен обработать её как 'unauthorized'.
    """
    middleware, auth_mock = make_middleware_with_mock()

    auth_mock.validate.side_effect = ConnectionError("IdP unavailable")

    token = "any_token"
    result = middleware.handle_request(token)

    assert result == {"status": "unauthorized"}
    auth_mock.validate.assert_called_once_with(token)
