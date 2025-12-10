# TPO-3/src/service.py

from typing import Dict, Any


class AuthClient:
    def validate(self, token: str) -> Dict[str, Any]:
        """
        Имитация клиента внешнего IdP.

        В реальном сервисе здесь была бы HTTP-валидация JWT токена
        через /userinfo или /introspect.

        В учебном проекте мы оставляем простую реализацию, но в
        юнит-тестах ВСЕГДА мокируем этот метод, чтобы не зависеть от
        сети, секретов и формата реального ответа.
        """
        # обращение к /userinfo или introspect
        if token == "valid_token":
            return {"user_id": "usr_1", "role": "user"}
        else:
            # токен невалиден или просрочен
            raise PermissionError("Invalid or expired token")


class AuthMiddleware:
    def __init__(self, auth_client: AuthClient):
        self.auth = auth_client

    def handle_request(self, token: str) -> Dict[str, Any]:
        """
        Обёртка над AuthClient.validate().

        Задача middleware — превратить результат в доменную структуру и
        «заглушить» любые ошибки валидации токена, вернув status='unauthorized'.
        """
        try:
            user = self.auth.validate(token)
            return {"status": "authorized", "user": user}
        except (PermissionError, ConnectionError, TimeoutError):
            # PermissionError — токен невалиден / просрочен;
            # ConnectionError/TimeoutError — IdP недоступен, но мы
            # всё равно отказываем в доступе (отказ по умолчанию).
            return {"status": "unauthorized"}
