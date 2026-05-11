"""Модуль views — генерация JSON-ответов для веб-страниц «Главная» и «События»."""

import json
import logging
import os
from datetime import datetime
from typing import Any

import pandas as pd
import requests
from dotenv import load_dotenv

from src.utils import read_excel, read_user_settings

load_dotenv()

logger = logging.getLogger("views")
logger.setLevel(logging.DEBUG)

_log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(_log_dir, exist_ok=True)
_fh = logging.FileHandler(os.path.join(_log_dir, "views.log"), mode="w", encoding="utf-8")
_fh.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
logger.addHandler(_fh)

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "operations.xlsx")
SETTINGS_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "user_settings.json")


def _get_greeting(hour: int) -> str:
    """Возвращает приветствие на основе часа суток."""
    if 6 <= hour <= 11:
        return "Доброе утро"
    elif 12 <= hour <= 17:
        return "Добрый день"
    elif 18 <= hour <= 22:
        return "Добрый вечер"
    else:
        return "Доброй ночи"


def _filter_by_date_range(df: pd.DataFrame, end_date: datetime) -> pd.DataFrame:
    """Фильтрует DataFrame: от начала месяца до указанной даты включительно."""
    df = df.copy()
    df["_dt"] = pd.to_datetime(df["Дата операции"], format="%d.%m.%Y %H:%M:%S")
    start = end_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    mask = (df["_dt"] >= start) & (df["_dt"] <= end_date)
    result = df.loc[mask].drop(columns=["_dt"])
    return result


def _get_cards_info(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Собирает информацию по картам: последние 4 цифры, общая сумма расходов, кешбэк."""
    expenses = df[df["Сумма операции"] < 0].copy()
    if expenses.empty:
        return []
    expenses["abs_amount"] = expenses["Сумма операции"].abs()
    grouped = expenses.groupby("Номер карты")["abs_amount"].sum()
    cards: list[dict[str, Any]] = []
    for card, total in grouped.items():
        last_digits = str(card).replace("*", "")
        cashback = round(float(total) / 100, 2)
        cards.append(
            {
                "last_digits": last_digits,
                "total_spent": round(float(total), 2),
                "cashback": cashback,
            }
        )
    return cards


def _get_top_transactions(df: pd.DataFrame, n: int = 5) -> list[dict[str, Any]]:
    """Возвращает топ-N транзакций по абсолютной сумме платежа."""
    df_sorted = df.copy()
    df_sorted["_abs"] = df_sorted["Сумма платежа"].abs()
    df_sorted = df_sorted.nlargest(n, "_abs")
    result: list[dict[str, Any]] = []
    for _, row in df_sorted.iterrows():
        dt = pd.to_datetime(row["Дата операции"], format="%d.%m.%Y %H:%M:%S")
        result.append(
            {
                "date": dt.strftime("%d.%m.%Y"),
                "amount": round(float(row["Сумма платежа"]), 2),
                "category": str(row["Категория"]),
                "description": str(row["Описание"]),
            }
        )
    return result


def _get_currency_rates(currencies: list[str]) -> list[dict[str, Any]]:
    """Получает курсы валют через API."""
    rates: list[dict[str, Any]] = []
    api_key = os.getenv("API_KEY_CURRENCY", "")
    for currency in currencies:
        try:
            url = f"https://api.apilayer.com/exchangerates_data/latest?symbols=RUB&base={currency}"
            headers = {"apikey": api_key}
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()
            rate = float(data["rates"]["RUB"])
            rates.append({"currency": currency, "rate": round(rate, 2)})
        except Exception as exc:
            logger.error("Ошибка получения курса %s: %s", currency, exc)
            rates.append({"currency": currency, "rate": 0.0})
    return rates


def _get_stock_prices(stocks: list[str]) -> list[dict[str, Any]]:
    """Получает цены акций через API."""
    prices: list[dict[str, Any]] = []
    api_key = os.getenv("API_KEY_STOCKS", "")
    for stock in stocks:
        try:
            url = (
                f"https://www.alphavantage.co/query"
                f"?function=GLOBAL_QUOTE&symbol={stock}&apikey={api_key}"
            )
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            price = float(data["Global Quote"]["05. price"])
            prices.append({"stock": stock, "price": round(price, 2)})
        except Exception as exc:
            logger.error("Ошибка получения цены акции %s: %s", stock, exc)
            prices.append({"stock": stock, "price": 0.0})
    return prices


def main_page(date_str: str) -> str:
    """Генерирует JSON-ответ для страницы «Главная».

    Args:
        date_str: Строка с датой и временем в формате ``YYYY-MM-DD HH:MM:SS``.

    Returns:
        JSON-строка с приветствием, картами, топ-5 транзакциями, курсами валют и акциями.
    """
    logger.info("Формирую главную страницу для даты %s", date_str)
    dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")

    df = read_excel(DATA_PATH)
    settings = read_user_settings(SETTINGS_PATH)

    # Фильтрация по диапазону дат (начало месяца — указанная дата)
    filtered = _filter_by_date_range(df, dt)
    # Только успешные операции
    filtered = filtered[filtered["Статус"] == "OK"]

    greeting = _get_greeting(dt.hour)
    cards = _get_cards_info(filtered)
    top_transactions = _get_top_transactions(filtered)
    currency_rates = _get_currency_rates(settings.get("user_currencies", []))
    stock_prices = _get_stock_prices(settings.get("user_stocks", []))

    result: dict[str, Any] = {
        "greeting": greeting,
        "cards": cards,
        "top_transactions": top_transactions,
        "currency_rates": currency_rates,
        "stock_prices": stock_prices,
    }
    logger.info("Главная страница сформирована")
    return json.dumps(result, ensure_ascii=False, indent=2)


def _get_events_date_range(
    dt: datetime, period: str
) -> datetime:
    """Вычисляет начальную дату диапазона для страницы «События»."""
    if period == "W":
        # Начало недели (понедельник)
        start = dt - pd.Timedelta(days=dt.weekday())
        return start.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "M":
        return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    elif period == "Y":
        return dt.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    elif period == "ALL":
        return datetime(2000, 1, 1)
    else:
        return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _build_expenses(df: pd.DataFrame) -> dict[str, Any]:
    """Формирует блок «Расходы» для страницы «События»."""
    expenses = df[df["Сумма операции"] < 0].copy()
    expenses["abs_amount"] = expenses["Сумма операции"].abs()

    total = int(round(expenses["abs_amount"].sum()))

    # Группировка по категориям
    by_cat = expenses.groupby("Категория")["abs_amount"].sum().sort_values(ascending=False)

    # «Наличные» и «Переводы» отдельно
    special_cats = ["Наличные", "Переводы"]
    transfers_and_cash: list[dict[str, Any]] = []
    for cat in special_cats:
        if cat in by_cat.index:
            transfers_and_cash.append({"category": cat, "amount": int(round(by_cat[cat]))})

    # Основные — без Наличные/Переводы, топ-7 + Остальное
    main_cats = by_cat.drop(labels=[c for c in special_cats if c in by_cat.index])
    top7 = main_cats.head(7)
    rest = main_cats.iloc[7:].sum() if len(main_cats) > 7 else 0

    main: list[dict[str, Any]] = [
        {"category": str(cat), "amount": int(round(val))} for cat, val in top7.items()
    ]
    if rest > 0:
        main.append({"category": "Остальное", "amount": int(round(rest))})

    # Переводы и наличные отсортированы по убыванию
    transfers_and_cash.sort(key=lambda x: x["amount"], reverse=True)

    return {
        "total_amount": total,
        "main": main,
        "transfers_and_cash": transfers_and_cash,
    }


def _build_income(df: pd.DataFrame) -> dict[str, Any]:
    """Формирует блок «Поступления» для страницы «События»."""
    income = df[df["Сумма операции"] > 0].copy()
    total = int(round(income["Сумма операции"].sum()))

    by_cat = income.groupby("Категория")["Сумма операции"].sum().sort_values(ascending=False)
    main: list[dict[str, Any]] = [
        {"category": str(cat), "amount": int(round(val))} for cat, val in by_cat.items()
    ]

    return {
        "total_amount": total,
        "main": main,
    }


def events_page(date_str: str, period: str = "M") -> str:
    """Генерирует JSON-ответ для страницы «События».

    Args:
        date_str: Строка с датой в формате ``YYYY-MM-DD HH:MM:SS``.
        period: Диапазон данных: ``W`` (неделя), ``M`` (месяц), ``Y`` (год), ``ALL``.

    Returns:
        JSON-строка с расходами, поступлениями, курсами валют и акциями.
    """
    logger.info("Формирую страницу событий для даты %s, период %s", date_str, period)
    dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")

    df = read_excel(DATA_PATH)
    settings = read_user_settings(SETTINGS_PATH)

    # Определяем диапазон
    start = _get_events_date_range(dt, period)
    df["_dt"] = pd.to_datetime(df["Дата операции"], format="%d.%m.%Y %H:%M:%S")
    filtered = df[(df["_dt"] >= start) & (df["_dt"] <= dt) & (df["Статус"] == "OK")].copy()
    filtered = filtered.drop(columns=["_dt"])

    expenses = _build_expenses(filtered)
    income = _build_income(filtered)
    currency_rates = _get_currency_rates(settings.get("user_currencies", []))
    stock_prices = _get_stock_prices(settings.get("user_stocks", []))

    result: dict[str, Any] = {
        "expenses": expenses,
        "income": income,
        "currency_rates": currency_rates,
        "stock_prices": stock_prices,
    }
    logger.info("Страница событий сформирована")
    return json.dumps(result, ensure_ascii=False, indent=2)
