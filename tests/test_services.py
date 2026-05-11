"""Тесты модуля src.services."""

import json
from typing import Any

import pytest

from src.services import (
    cashback_categories,
    investment_bank,
    search_personal_transfers,
    search_phone_numbers,
    simple_search,
)


@pytest.fixture
def sample_transactions() -> list[dict[str, Any]]:
    """Набор тестовых транзакций."""
    return [
        {
            "Дата операции": "15.12.2021 10:00:00",
            "Сумма операции": -500.0,
            "Категория": "Супермаркеты",
            "Описание": "Магнит",
        },
        {
            "Дата операции": "20.12.2021 12:00:00",
            "Сумма операции": -300.0,
            "Категория": "Фастфуд",
            "Описание": "Макдоналдс",
        },
        {
            "Дата операции": "25.12.2021 14:00:00",
            "Сумма операции": -1200.0,
            "Категория": "Супермаркеты",
            "Описание": "Лента",
        },
        {
            "Дата операции": "10.11.2021 09:00:00",
            "Сумма операции": -200.0,
            "Категория": "Фастфуд",
            "Описание": "KFC",
        },
        {
            "Дата операции": "05.12.2021 16:00:00",
            "Сумма операции": 50000.0,
            "Категория": "Зарплата",
            "Описание": "Зарплата",
        },
    ]


class TestCashbackCategories:
    """Тесты функции cashback_categories."""

    def test_correct_calculation(self, sample_transactions: list[dict[str, Any]]) -> None:
        """Кешбэк рассчитывается как сумма/100."""
        result = json.loads(cashback_categories(sample_transactions, 2021, 12))
        # Супермаркеты: (500+1200)/100=17, Фастфуд: 300/100=3
        assert result["Супермаркеты"] == 17
        assert result["Фастфуд"] == 3

    def test_top3_only(self, sample_transactions: list[dict[str, Any]]) -> None:
        """Возвращается не более 3 категорий."""
        result = json.loads(cashback_categories(sample_transactions, 2021, 12))
        assert len(result) <= 3

    def test_no_transactions_for_month(self, sample_transactions: list[dict[str, Any]]) -> None:
        """Нет транзакций за указанный месяц → пустой словарь."""
        result = json.loads(cashback_categories(sample_transactions, 2020, 1))
        assert result == {}

    def test_excludes_income(self, sample_transactions: list[dict[str, Any]]) -> None:
        """Поступления не учитываются в кешбэке."""
        result = json.loads(cashback_categories(sample_transactions, 2021, 12))
        assert "Зарплата" not in result

    def test_returns_valid_json(self, sample_transactions: list[dict[str, Any]]) -> None:
        """Результат — валидный JSON."""
        result = cashback_categories(sample_transactions, 2021, 12)
        parsed = json.loads(result)
        assert isinstance(parsed, dict)


class TestInvestmentBank:
    """Тесты функции investment_bank."""

    def test_rounding_to_10(self) -> None:
        """Округление до 10: 154 → 160, сбережения = 6."""
        txns = [{"Дата операции": "15.12.2021 10:00:00", "Сумма операции": -154.0}]
        result = investment_bank("2021-12", txns, 10)
        assert result == 6.0

    def test_rounding_to_50(self) -> None:
        """Округление до 50: 1712 → 1750, сбережения = 38."""
        txns = [{"Дата операции": "15.12.2021 10:00:00", "Сумма операции": -1712.0}]
        result = investment_bank("2021-12", txns, 50)
        assert result == 38.0

    def test_rounding_to_100(self) -> None:
        """Округление до 100: 250 → 300, сбережения = 50."""
        txns = [{"Дата операции": "15.12.2021 10:00:00", "Сумма операции": -250.0}]
        result = investment_bank("2021-12", txns, 100)
        assert result == 50.0

    def test_exact_multiple(self) -> None:
        """Сумма кратна limit → сбережения = 0."""
        txns = [{"Дата операции": "15.12.2021 10:00:00", "Сумма операции": -100.0}]
        result = investment_bank("2021-12", txns, 10)
        assert result == 0.0

    def test_multiple_transactions(self) -> None:
        """Несколько транзакций суммируются."""
        txns = [
            {"Дата операции": "15.12.2021 10:00:00", "Сумма операции": -154.0},
            {"Дата операции": "20.12.2021 12:00:00", "Сумма операции": -237.0},
        ]
        # 154→160 (6) + 237→240 (3) = 9
        result = investment_bank("2021-12", txns, 10)
        assert result == 9.0

    def test_ignores_other_months(self) -> None:
        """Транзакции другого месяца не учитываются."""
        txns = [{"Дата операции": "15.11.2021 10:00:00", "Сумма операции": -154.0}]
        result = investment_bank("2021-12", txns, 10)
        assert result == 0.0

    def test_ignores_income(self) -> None:
        """Поступления не учитываются."""
        txns = [{"Дата операции": "15.12.2021 10:00:00", "Сумма операции": 5000.0}]
        result = investment_bank("2021-12", txns, 10)
        assert result == 0.0


class TestSimpleSearch:
    """Тесты функции simple_search."""

    def test_search_by_description(self, sample_transactions: list[dict[str, Any]]) -> None:
        """Поиск по описанию."""
        result = json.loads(simple_search(sample_transactions, "Магнит"))
        assert len(result) == 1
        assert result[0]["Описание"] == "Магнит"

    def test_search_case_insensitive(self, sample_transactions: list[dict[str, Any]]) -> None:
        """Поиск регистронезависимый."""
        result = json.loads(simple_search(sample_transactions, "магнит"))
        assert len(result) == 1

    def test_search_by_category(self, sample_transactions: list[dict[str, Any]]) -> None:
        """Поиск по категории."""
        result = json.loads(simple_search(sample_transactions, "Супермаркеты"))
        assert len(result) == 2

    def test_search_no_match(self, sample_transactions: list[dict[str, Any]]) -> None:
        """Нет совпадений → пустой список."""
        result = json.loads(simple_search(sample_transactions, "Несуществующее"))
        assert result == []

    def test_search_empty_list(self) -> None:
        """Поиск в пустом списке → пустой результат."""
        result = json.loads(simple_search([], "test"))
        assert result == []


class TestSearchPhoneNumbers:
    """Тесты функции search_phone_numbers."""

    def test_finds_phone_numbers(self) -> None:
        """Находит транзакции с телефонными номерами."""
        txns = [
            {"Описание": "Я МТС +7 921 11-22-33", "Категория": "Мобильная связь"},
            {"Описание": "Тинькофф Мобайл +7 995 555-55-55", "Категория": "Мобильная связь"},
            {"Описание": "Магнит", "Категория": "Супермаркеты"},
        ]
        result = json.loads(search_phone_numbers(txns))
        assert len(result) == 2

    def test_no_phone_numbers(self) -> None:
        """Нет номеров → пустой список."""
        txns = [{"Описание": "Покупка", "Категория": "Другое"}]
        result = json.loads(search_phone_numbers(txns))
        assert result == []

    def test_empty_list(self) -> None:
        """Пустой список → пустой результат."""
        result = json.loads(search_phone_numbers([]))
        assert result == []

    def test_8_format(self) -> None:
        """Формат 8XXXXXXXXXX."""
        txns = [{"Описание": "Оплата 89001234567", "Категория": "Связь"}]
        result = json.loads(search_phone_numbers(txns))
        assert len(result) == 1


class TestSearchPersonalTransfers:
    """Тесты функции search_personal_transfers."""

    def test_finds_personal_transfers(self) -> None:
        """Находит переводы физлицам (Имя Ф.)."""
        txns = [
            {"Категория": "Переводы", "Описание": "Константин Л."},
            {"Категория": "Переводы", "Описание": "Перевод Кредитная карта. ТП 10.2 RUR"},
            {"Категория": "Супермаркеты", "Описание": "Магнит"},
            {"Категория": "Переводы", "Описание": "Дмитрий Ш."},
        ]
        result = json.loads(search_personal_transfers(txns))
        assert len(result) == 2
        names = [r["Описание"] for r in result]
        assert "Константин Л." in names
        assert "Дмитрий Ш." in names

    def test_not_transfer_category(self) -> None:
        """Не категория «Переводы» → не найдено."""
        txns = [{"Категория": "Другое", "Описание": "Валерий А."}]
        result = json.loads(search_personal_transfers(txns))
        assert result == []

    def test_no_name_pattern(self) -> None:
        """Описание не соответствует шаблону «Имя Ф.» → не найдено."""
        txns = [{"Категория": "Переводы", "Описание": "На р/с ООО ФОРТУНА"}]
        result = json.loads(search_personal_transfers(txns))
        assert result == []

    def test_empty_list(self) -> None:
        """Пустой список → пустой результат."""
        result = json.loads(search_personal_transfers([]))
        assert result == []
