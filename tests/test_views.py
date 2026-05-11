"""Тесты модуля src.views."""

import json
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from src.views import (
    _build_expenses,
    _build_income,
    _filter_by_date_range,
    _get_cards_info,
    _get_currency_rates,
    _get_greeting,
    _get_stock_prices,
    _get_top_transactions,
    events_page,
    main_page,
)


class TestGetGreeting:
    """Тесты функции _get_greeting."""

    @pytest.mark.parametrize(
        ("hour", "expected"),
        [
            (6, "Доброе утро"),
            (11, "Доброе утро"),
            (12, "Добрый день"),
            (17, "Добрый день"),
            (18, "Добрый вечер"),
            (22, "Добрый вечер"),
            (23, "Доброй ночи"),
            (0, "Доброй ночи"),
            (5, "Доброй ночи"),
        ],
    )
    def test_greeting_by_hour(self, hour: int, expected: str) -> None:
        """Приветствие соответствует временному интервалу."""
        assert _get_greeting(hour) == expected


class TestFilterByDateRange:
    """Тесты функции _filter_by_date_range."""

    def test_filters_correctly(self) -> None:
        """Фильтрация с начала месяца до указанной даты."""
        from datetime import datetime

        df = pd.DataFrame(
            {
                "Дата операции": [
                    "15.12.2021 10:00:00",
                    "01.12.2021 00:00:00",
                    "30.11.2021 23:59:59",
                    "20.12.2021 12:00:00",
                ],
            }
        )
        end = datetime(2021, 12, 15, 23, 59, 59)
        result = _filter_by_date_range(df, end)
        assert len(result) == 2

    def test_empty_dataframe(self) -> None:
        """Пустой DataFrame → пустой результат."""
        from datetime import datetime

        df = pd.DataFrame({"Дата операции": pd.Series(dtype="str")})
        result = _filter_by_date_range(df, datetime(2021, 12, 31))
        assert result.empty


class TestGetCardsInfo:
    """Тесты функции _get_cards_info."""

    def test_calculates_totals(self) -> None:
        """Подсчёт сумм расходов и кешбэка по картам."""
        df = pd.DataFrame(
            {
                "Номер карты": ["*1234", "*1234", "*5678"],
                "Сумма операции": [-100.0, -200.0, -50.0],
            }
        )
        result = _get_cards_info(df)
        assert len(result) == 2
        card_1234 = next(c for c in result if c["last_digits"] == "1234")
        assert card_1234["total_spent"] == 300.0
        assert card_1234["cashback"] == 3.0

    def test_empty_dataframe(self) -> None:
        """Нет расходов → пустой список."""
        df = pd.DataFrame({"Номер карты": ["*1234"], "Сумма операции": [100.0]})
        assert _get_cards_info(df) == []


class TestGetTopTransactions:
    """Тесты функции _get_top_transactions."""

    def test_returns_top_n(self) -> None:
        """Возвращает N транзакций с наибольшей суммой."""
        df = pd.DataFrame(
            {
                "Дата операции": ["01.12.2021 10:00:00"] * 6,
                "Сумма платежа": [-500, -300, -100, -800, -200, -50],
                "Категория": ["A", "B", "C", "D", "E", "F"],
                "Описание": ["d1", "d2", "d3", "d4", "d5", "d6"],
            }
        )
        result = _get_top_transactions(df, n=3)
        assert len(result) == 3
        amounts = [t["amount"] for t in result]
        assert abs(amounts[0]) >= abs(amounts[1]) >= abs(amounts[2])

    def test_date_format(self) -> None:
        """Дата в формате dd.mm.yyyy."""
        df = pd.DataFrame(
            {
                "Дата операции": ["15.06.2021 14:30:00"],
                "Сумма платежа": [-100],
                "Категория": ["Тест"],
                "Описание": ["Описание"],
            }
        )
        result = _get_top_transactions(df, n=1)
        assert result[0]["date"] == "15.06.2021"


class TestGetCurrencyRates:
    """Тесты функции _get_currency_rates."""

    @patch("src.views.requests.get")
    def test_success(self, mock_get: MagicMock) -> None:
        """Успешное получение курса валюты."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"rates": {"RUB": 73.5}}
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        result = _get_currency_rates(["USD"])
        assert len(result) == 1
        assert result[0]["currency"] == "USD"
        assert result[0]["rate"] == 73.5

    @patch("src.views.requests.get", side_effect=Exception("API error"))
    def test_api_error(self, mock_get: MagicMock) -> None:
        """Ошибка API → rate = 0."""
        result = _get_currency_rates(["USD"])
        assert result[0]["rate"] == 0.0

    def test_empty_list(self) -> None:
        """Пустой список валют → пустой результат."""
        assert _get_currency_rates([]) == []


class TestGetStockPrices:
    """Тесты функции _get_stock_prices."""

    @patch("src.views.requests.get")
    def test_success(self, mock_get: MagicMock) -> None:
        """Успешное получение цены акции."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"Global Quote": {"05. price": "150.25"}}
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        result = _get_stock_prices(["AAPL"])
        assert result[0]["stock"] == "AAPL"
        assert result[0]["price"] == 150.25

    @patch("src.views.requests.get", side_effect=Exception("API error"))
    def test_api_error(self, mock_get: MagicMock) -> None:
        """Ошибка API → price = 0."""
        result = _get_stock_prices(["AAPL"])
        assert result[0]["price"] == 0.0


class TestBuildExpenses:
    """Тесты функции _build_expenses."""

    def test_top7_and_rest(self) -> None:
        """Топ-7 категорий + «Остальное»."""
        categories = [f"Cat{i}" for i in range(10)]
        amounts = [-(i + 1) * 100 for i in range(10)]
        df = pd.DataFrame({"Категория": categories, "Сумма операции": amounts})
        result = _build_expenses(df)
        main = result["main"]
        # 10 категорий без Наличные/Переводы → 7 + Остальное = 8
        assert len(main) <= 8
        assert result["total_amount"] > 0

    def test_transfers_and_cash(self) -> None:
        """Наличные и Переводы выделены отдельно."""
        df = pd.DataFrame(
            {
                "Категория": ["Наличные", "Переводы", "Супермаркеты"],
                "Сумма операции": [-500, -200, -300],
            }
        )
        result = _build_expenses(df)
        cats = [item["category"] for item in result["transfers_and_cash"]]
        assert "Наличные" in cats
        assert "Переводы" in cats

    def test_empty_df(self) -> None:
        """Пустой DataFrame → нули."""
        df = pd.DataFrame({"Категория": pd.Series(dtype="str"), "Сумма операции": pd.Series(dtype="float")})
        result = _build_expenses(df)
        assert result["total_amount"] == 0


class TestBuildIncome:
    """Тесты функции _build_income."""

    def test_income_sum(self) -> None:
        """Подсчёт суммы поступлений."""
        df = pd.DataFrame(
            {
                "Категория": ["Зарплата", "Бонусы"],
                "Сумма операции": [50000, 5000],
            }
        )
        result = _build_income(df)
        assert result["total_amount"] == 55000

    def test_no_income(self) -> None:
        """Нет поступлений → total = 0."""
        df = pd.DataFrame(
            {
                "Категория": ["Супермаркеты"],
                "Сумма операции": [-100],
            }
        )
        result = _build_income(df)
        assert result["total_amount"] == 0


class TestMainPage:
    """Тесты функции main_page."""

    @patch("src.views._get_stock_prices", return_value=[])
    @patch("src.views._get_currency_rates", return_value=[])
    @patch("src.views.read_user_settings", return_value={"user_currencies": [], "user_stocks": []})
    @patch("src.views.read_excel")
    def test_main_page_structure(
        self, mock_read: MagicMock, mock_settings: MagicMock, mock_rates: MagicMock, mock_stocks: MagicMock
    ) -> None:
        """JSON содержит все обязательные ключи."""
        mock_read.return_value = pd.DataFrame(
            {
                "Дата операции": ["15.12.2021 14:00:00"],
                "Статус": ["OK"],
                "Номер карты": ["*1234"],
                "Сумма операции": [-500.0],
                "Сумма платежа": [-500.0],
                "Категория": ["Супермаркеты"],
                "Описание": ["Магнит"],
            }
        )
        result = json.loads(main_page("2021-12-31 14:00:00"))
        assert "greeting" in result
        assert "cards" in result
        assert "top_transactions" in result
        assert "currency_rates" in result
        assert "stock_prices" in result

    @patch("src.views._get_stock_prices", return_value=[])
    @patch("src.views._get_currency_rates", return_value=[])
    @patch("src.views.read_user_settings", return_value={"user_currencies": [], "user_stocks": []})
    @patch("src.views.read_excel")
    def test_greeting_afternoon(
        self, mock_read: MagicMock, mock_settings: MagicMock, mock_rates: MagicMock, mock_stocks: MagicMock
    ) -> None:
        """Приветствие «Добрый день» в 14:00."""
        mock_read.return_value = pd.DataFrame(
            {
                "Дата операции": pd.Series(dtype="str"),
                "Статус": pd.Series(dtype="str"),
                "Номер карты": pd.Series(dtype="str"),
                "Сумма операции": pd.Series(dtype="float"),
                "Сумма платежа": pd.Series(dtype="float"),
                "Категория": pd.Series(dtype="str"),
                "Описание": pd.Series(dtype="str"),
            }
        )
        result = json.loads(main_page("2021-12-31 14:00:00"))
        assert result["greeting"] == "Добрый день"


class TestEventsPage:
    """Тесты функции events_page."""

    @patch("src.views._get_stock_prices", return_value=[])
    @patch("src.views._get_currency_rates", return_value=[])
    @patch("src.views.read_user_settings", return_value={"user_currencies": [], "user_stocks": []})
    @patch("src.views.read_excel")
    def test_events_page_structure(
        self, mock_read: MagicMock, mock_settings: MagicMock, mock_rates: MagicMock, mock_stocks: MagicMock
    ) -> None:
        """JSON содержит все обязательные ключи."""
        mock_read.return_value = pd.DataFrame(
            {
                "Дата операции": ["15.12.2021 14:00:00"],
                "Статус": ["OK"],
                "Сумма операции": [-500.0],
                "Категория": ["Супермаркеты"],
            }
        )
        result = json.loads(events_page("2021-12-31 14:00:00"))
        assert "expenses" in result
        assert "income" in result
        assert "currency_rates" in result
        assert "stock_prices" in result

    @patch("src.views._get_stock_prices", return_value=[])
    @patch("src.views._get_currency_rates", return_value=[])
    @patch("src.views.read_user_settings", return_value={"user_currencies": [], "user_stocks": []})
    @patch("src.views.read_excel")
    def test_events_expenses_keys(
        self, mock_read: MagicMock, mock_settings: MagicMock, mock_rates: MagicMock, mock_stocks: MagicMock
    ) -> None:
        """Блок expenses содержит total_amount, main, transfers_and_cash."""
        mock_read.return_value = pd.DataFrame(
            {
                "Дата операции": ["15.12.2021 14:00:00"],
                "Статус": ["OK"],
                "Сумма операции": [-300.0],
                "Категория": ["Фастфуд"],
            }
        )
        result = json.loads(events_page("2021-12-31 14:00:00"))
        expenses = result["expenses"]
        assert "total_amount" in expenses
        assert "main" in expenses
        assert "transfers_and_cash" in expenses
