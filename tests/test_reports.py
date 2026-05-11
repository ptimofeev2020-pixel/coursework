"""Тесты модуля src.reports."""

from typing import Any

import pandas as pd
import pytest

from src.reports import (
    _parse_date,
    report_to_file,
    spending_by_category,
    spending_by_weekday,
    spending_by_workday,
)


@pytest.fixture
def sample_df() -> pd.DataFrame:
    """Тестовый DataFrame с транзакциями."""
    return pd.DataFrame(
        {
            "Дата операции": [
                "15.12.2021 10:00:00",
                "16.12.2021 12:00:00",
                "17.12.2021 14:00:00",
                "18.12.2021 09:00:00",  # суббота
                "19.12.2021 11:00:00",  # воскресенье
                "10.11.2021 10:00:00",
                "05.10.2021 16:00:00",
            ],
            "Статус": ["OK", "OK", "OK", "OK", "OK", "OK", "OK"],
            "Сумма операции": [-500.0, -300.0, -200.0, -400.0, -150.0, -100.0, -250.0],
            "Категория": [
                "Супермаркеты",
                "Фастфуд",
                "Супермаркеты",
                "Развлечения",
                "Супермаркеты",
                "Фастфуд",
                "Медицина",
            ],
        }
    )


class TestReportToFile:
    """Тесты декоратора report_to_file."""

    def test_writes_file(self, tmp_path: Any) -> None:
        """Декоратор записывает результат в файл."""
        filepath = str(tmp_path / "test_report.txt")

        @report_to_file(filename=filepath)
        def dummy_report() -> pd.DataFrame:
            return pd.DataFrame({"col": [1, 2, 3]})

        dummy_report()
        with open(filepath) as f:
            content = f.read()
        assert "1" in content

    def test_default_filename(self, tmp_path: Any, monkeypatch: Any) -> None:
        """Без параметра — файл именуется <функция>_report.txt."""
        monkeypatch.chdir(tmp_path)

        @report_to_file()
        def my_func() -> pd.DataFrame:
            return pd.DataFrame({"x": [1]})

        my_func()
        assert (tmp_path / "my_func_report.txt").exists()

    def test_returns_result(self) -> None:
        """Декоратор возвращает результат функции."""

        @report_to_file(filename="/tmp/test_ret.txt")
        def returns_df() -> pd.DataFrame:
            return pd.DataFrame({"a": [42]})

        result = returns_df()
        assert isinstance(result, pd.DataFrame)
        assert result["a"].iloc[0] == 42


class TestParseDate:
    """Тесты функции _parse_date."""

    def test_parse_valid_date(self) -> None:
        """Корректный формат YYYY-MM-DD."""
        dt = _parse_date("2021-12-31")
        assert dt.year == 2021
        assert dt.month == 12
        assert dt.day == 31

    def test_parse_none(self) -> None:
        """None → текущая дата."""
        dt = _parse_date(None)
        assert dt is not None


class TestSpendingByCategory:
    """Тесты функции spending_by_category."""

    def test_filters_by_category(self, sample_df: pd.DataFrame, tmp_path: Any, monkeypatch: Any) -> None:
        """Возвращает только указанную категорию."""
        monkeypatch.chdir(tmp_path)
        result = spending_by_category(sample_df, "Супермаркеты", "2021-12-31")
        assert all(result["Категория"] == "Супермаркеты")

    def test_last_3_months(self, sample_df: pd.DataFrame, tmp_path: Any, monkeypatch: Any) -> None:
        """Учитываются только последние 3 месяца."""
        monkeypatch.chdir(tmp_path)
        result = spending_by_category(sample_df, "Медицина", "2021-12-31")
        assert len(result) == 1  # 05.10.2021 в пределах 90 дней от 31.12.2021

    def test_no_category_match(self, sample_df: pd.DataFrame, tmp_path: Any, monkeypatch: Any) -> None:
        """Нет операций по категории → пустой DataFrame."""
        monkeypatch.chdir(tmp_path)
        result = spending_by_category(sample_df, "Кино", "2021-12-31")
        assert result.empty


class TestSpendingByWeekday:
    """Тесты функции spending_by_weekday."""

    def test_returns_weekdays(self, sample_df: pd.DataFrame, tmp_path: Any, monkeypatch: Any) -> None:
        """Результат содержит столбцы weekday и avg_amount."""
        monkeypatch.chdir(tmp_path)
        result = spending_by_weekday(sample_df, "2021-12-31")
        assert "weekday" in result.columns
        assert "avg_amount" in result.columns

    def test_seven_days(self, sample_df: pd.DataFrame, tmp_path: Any, monkeypatch: Any) -> None:
        """Результат содержит 7 дней недели."""
        monkeypatch.chdir(tmp_path)
        result = spending_by_weekday(sample_df, "2021-12-31")
        assert len(result) == 7


class TestSpendingByWorkday:
    """Тесты функции spending_by_workday."""

    def test_returns_day_types(self, sample_df: pd.DataFrame, tmp_path: Any, monkeypatch: Any) -> None:
        """Результат содержит рабочий и выходной день."""
        monkeypatch.chdir(tmp_path)
        result = spending_by_workday(sample_df, "2021-12-31")
        assert "day_type" in result.columns
        day_types = result["day_type"].tolist()
        assert "Рабочий день" in day_types or "Выходной" in day_types

    def test_avg_amount_positive(self, sample_df: pd.DataFrame, tmp_path: Any, monkeypatch: Any) -> None:
        """Средние траты положительные (берётся abs)."""
        monkeypatch.chdir(tmp_path)
        result = spending_by_workday(sample_df, "2021-12-31")
        assert all(result["avg_amount"] >= 0)
