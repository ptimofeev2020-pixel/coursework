"""Модуль reports — отчёты по банковским транзакциям с декоратором записи в файл."""

import functools
import logging
import os
from datetime import datetime, timedelta
from typing import Any, Callable, Optional

import pandas as pd

logger = logging.getLogger("reports")
logger.setLevel(logging.DEBUG)

_log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(_log_dir, exist_ok=True)
_fh = logging.FileHandler(os.path.join(_log_dir, "reports.log"), mode="w", encoding="utf-8")
_fh.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
logger.addHandler(_fh)


def report_to_file(filename: Optional[str] = None) -> Callable[..., Any]:
    """Декоратор, записывающий результат функции-отчёта в файл.

    Если ``filename`` не указан, файл именуется по шаблону
    ``<имя_функции>_report.txt``.

    Args:
        filename: Имя файла для записи отчёта (опционально).

    Returns:
        Декоратор для функции-отчёта.
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            result = func(*args, **kwargs)
            out_name = filename if filename else f"{func.__name__}_report.txt"
            logger.info("Записываю отчёт в файл %s", out_name)
            with open(out_name, "w", encoding="utf-8") as f:
                f.write(result.to_string())
            return result

        return wrapper

    return decorator


def _parse_date(date_str: Optional[str]) -> datetime:
    """Парсит строку даты или возвращает текущую дату."""
    if date_str is None:
        return datetime.now()
    return datetime.strptime(date_str, "%Y-%m-%d")


def _prepare_df(transactions: pd.DataFrame, date: Optional[str] = None) -> tuple[pd.DataFrame, datetime]:
    """Подготавливает DataFrame: фильтрует по дате (3 месяца назад) и только расходы."""
    dt = _parse_date(date)
    df = transactions.copy()
    df["_dt"] = pd.to_datetime(df["Дата операции"], format="%d.%m.%Y %H:%M:%S")
    start = dt - timedelta(days=90)
    mask = (df["_dt"] >= start) & (df["_dt"] <= dt) & (df["Статус"] == "OK")
    filtered = df.loc[mask].copy()
    return filtered, dt


@report_to_file()
def spending_by_category(
    transactions: pd.DataFrame,
    category: str,
    date: Optional[str] = None,
) -> pd.DataFrame:
    """Возвращает траты по заданной категории за последние 3 месяца.

    Args:
        transactions: DataFrame с транзакциями.
        category: Название категории.
        date: Опциональная дата в формате ``YYYY-MM-DD``.
              Если не указана, используется текущая дата.

    Returns:
        DataFrame с тратами по указанной категории.
    """
    logger.info("Отчёт по категории '%s'", category)
    filtered, _ = _prepare_df(transactions, date)
    expenses = filtered[filtered["Сумма операции"] < 0]
    result = expenses[expenses["Категория"] == category]
    return result.drop(columns=["_dt"], errors="ignore")


@report_to_file()
def spending_by_weekday(
    transactions: pd.DataFrame,
    date: Optional[str] = None,
) -> pd.DataFrame:
    """Возвращает средние траты по дням недели за последние 3 месяца.

    Args:
        transactions: DataFrame с транзакциями.
        date: Опциональная дата в формате ``YYYY-MM-DD``.

    Returns:
        DataFrame со средними тратами по каждому дню недели.
    """
    logger.info("Отчёт по дням недели")
    filtered, _ = _prepare_df(transactions, date)
    expenses = filtered[filtered["Сумма операции"] < 0].copy()
    expenses["abs_amount"] = expenses["Сумма операции"].abs()
    expenses["weekday"] = expenses["_dt"].dt.day_name()

    weekday_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    result = expenses.groupby("weekday")["abs_amount"].mean().reindex(weekday_order).reset_index()
    result.columns = pd.Index(["weekday", "avg_amount"])
    result["avg_amount"] = result["avg_amount"].round(2)
    return result


@report_to_file()
def spending_by_workday(
    transactions: pd.DataFrame,
    date: Optional[str] = None,
) -> pd.DataFrame:
    """Возвращает средние траты в рабочие и выходные дни за последние 3 месяца.

    Args:
        transactions: DataFrame с транзакциями.
        date: Опциональная дата в формате ``YYYY-MM-DD``.

    Returns:
        DataFrame со средними тратами в рабочий и выходной день.
    """
    logger.info("Отчёт по рабочим/выходным дням")
    filtered, _ = _prepare_df(transactions, date)
    expenses = filtered[filtered["Сумма операции"] < 0].copy()
    expenses["abs_amount"] = expenses["Сумма операции"].abs()
    expenses["is_workday"] = expenses["_dt"].dt.weekday < 5

    result = expenses.groupby("is_workday")["abs_amount"].mean().reset_index()
    result["day_type"] = result["is_workday"].map({True: "Рабочий день", False: "Выходной"})
    result = result[["day_type", "abs_amount"]].copy()
    result.columns = pd.Index(["day_type", "avg_amount"])
    result["avg_amount"] = result["avg_amount"].round(2)
    return result
