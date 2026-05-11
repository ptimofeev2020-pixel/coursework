"""Тесты модуля src.utils."""

import json
from typing import Any
from unittest.mock import mock_open, patch

import pandas as pd

from src.utils import get_transactions_list, read_excel, read_user_settings


class TestReadExcel:
    """Тесты функции read_excel."""

    def test_read_valid_file(self, tmp_path: Any) -> None:
        """Чтение корректного Excel-файла."""
        df = pd.DataFrame({"A": [1, 2], "B": ["x", "y"]})
        path = str(tmp_path / "test.xlsx")
        df.to_excel(path, index=False)

        result = read_excel(path)
        assert len(result) == 2
        assert list(result.columns) == ["A", "B"]

    def test_read_nonexistent_file(self) -> None:
        """Чтение несуществующего файла → пустой DataFrame."""
        result = read_excel("/nonexistent/path.xlsx")
        assert isinstance(result, pd.DataFrame)
        assert result.empty

    def test_returns_dataframe(self, tmp_path: Any) -> None:
        """Результат — экземпляр DataFrame."""
        df = pd.DataFrame({"col": [1]})
        path = str(tmp_path / "test.xlsx")
        df.to_excel(path, index=False)
        assert isinstance(read_excel(path), pd.DataFrame)

    @patch("src.utils.pd.read_excel", side_effect=PermissionError("denied"))
    def test_permission_error(self, mock_read: Any) -> None:
        """Ошибка доступа → пустой DataFrame."""
        result = read_excel("some.xlsx")
        assert result.empty


class TestReadUserSettings:
    """Тесты функции read_user_settings."""

    def test_read_valid_settings(self, tmp_path: Any) -> None:
        """Чтение корректного JSON с настройками."""
        settings = {"user_currencies": ["USD"], "user_stocks": ["AAPL"]}
        path = str(tmp_path / "settings.json")
        with open(path, "w") as f:
            json.dump(settings, f)

        result = read_user_settings(path)
        assert result["user_currencies"] == ["USD"]
        assert result["user_stocks"] == ["AAPL"]

    def test_read_nonexistent_file(self) -> None:
        """Отсутствующий файл → дефолтные настройки."""
        result = read_user_settings("/nonexistent.json")
        assert result == {"user_currencies": [], "user_stocks": []}

    def test_read_invalid_json(self, tmp_path: Any) -> None:
        """Невалидный JSON → дефолтные настройки."""
        path = str(tmp_path / "bad.json")
        with open(path, "w") as f:
            f.write("not json")
        result = read_user_settings(path)
        assert result == {"user_currencies": [], "user_stocks": []}

    @patch("builtins.open", mock_open(read_data='{"user_currencies": ["EUR"], "user_stocks": []}'))
    def test_read_with_mock(self) -> None:
        """Чтение через mock_open."""
        result = read_user_settings("any.json")
        assert result["user_currencies"] == ["EUR"]


class TestGetTransactionsList:
    """Тесты функции get_transactions_list."""

    def test_converts_dataframe(self) -> None:
        """Преобразование DataFrame в список словарей."""
        df = pd.DataFrame({"id": [1, 2], "amount": [100, 200]})
        result = get_transactions_list(df)
        assert len(result) == 2
        assert result[0]["id"] == 1
        assert result[1]["amount"] == 200

    def test_empty_dataframe(self) -> None:
        """Пустой DataFrame → пустой список."""
        df = pd.DataFrame()
        result = get_transactions_list(df)
        assert result == []

    def test_returns_list(self) -> None:
        """Результат — список."""
        df = pd.DataFrame({"x": [1]})
        assert isinstance(get_transactions_list(df), list)
