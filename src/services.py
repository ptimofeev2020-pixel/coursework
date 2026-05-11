"""Модуль services — сервисы для анализа банковских транзакций.

Использует элементы функционального программирования (map, filter, reduce и др.).
"""

import json
import logging
import math
import os
import re
from functools import reduce
from typing import Any

logger = logging.getLogger("services")
logger.setLevel(logging.DEBUG)

_log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(_log_dir, exist_ok=True)
_fh = logging.FileHandler(os.path.join(_log_dir, "services.log"), mode="w", encoding="utf-8")
_fh.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
logger.addHandler(_fh)


def cashback_categories(data: list[dict[str, Any]], year: int, month: int) -> str:
    """Анализирует, какие категории были наиболее выгодными для кешбэка.

    Фильтрует транзакции за указанный год и месяц,
    суммирует расходы по категориям и рассчитывает потенциальный кешбэк
    (1 руб. на каждые 100 руб. расходов).

    Args:
        data: Список словарей-транзакций.
        year: Год для анализа.
        month: Месяц для анализа.

    Returns:
        JSON-строка с кешбэком по категориям (топ-3 по убыванию).
    """
    logger.info("Анализ кешбэка за %d-%02d", year, month)

    # Фильтрация по месяцу и году (функциональный стиль)
    def is_target_month(txn: dict[str, Any]) -> bool:
        date_str = str(txn.get("Дата операции", ""))
        try:
            parts = date_str.split(" ")[0].split(".")
            return int(parts[2]) == year and int(parts[1]) == month
        except (IndexError, ValueError):
            return False

    monthly = list(filter(is_target_month, data))
    # Только расходы (отрицательные суммы)
    expenses = list(filter(lambda t: float(t.get("Сумма операции", 0)) < 0, monthly))

    # Группировка по категориям через reduce
    def accumulate(acc: dict[str, float], txn: dict[str, Any]) -> dict[str, float]:
        cat = str(txn.get("Категория", "Другое"))
        amount = abs(float(txn.get("Сумма операции", 0)))
        acc[cat] = acc.get(cat, 0.0) + amount
        return acc

    by_category: dict[str, float] = reduce(accumulate, expenses, {})

    # Кешбэк = сумма / 100, округлено до целых
    cashback = {cat: round(total / 100) for cat, total in by_category.items()}

    # Топ-3 по кешбэку
    sorted_cats = dict(sorted(cashback.items(), key=lambda x: x[1], reverse=True)[:3])
    return json.dumps(sorted_cats, ensure_ascii=False, indent=2)


def investment_bank(month: str, transactions: list[dict[str, Any]], limit: int) -> float:
    """Рассчитывает сумму для «Инвесткопилки» через округление трат.

    Каждая трата за указанный месяц округляется вверх до ближайшего числа,
    кратного ``limit``. Разница между округлённой и фактической суммой
    откладывается в копилку.

    Args:
        month: Месяц в формате ``YYYY-MM``.
        transactions: Список словарей с полями ``Дата операции`` и ``Сумма операции``.
        limit: Шаг округления (10, 50 или 100).

    Returns:
        Общая сумма, отложенная в «Инвесткопилку».
    """
    logger.info("Расчёт Инвесткопилки за %s с лимитом %d", month, limit)

    target_year, target_month = month.split("-")

    def is_target_month(txn: dict[str, Any]) -> bool:
        date_str = str(txn.get("Дата операции", ""))
        try:
            parts = date_str.split(" ")[0].split(".")
            return parts[2] == target_year and parts[1] == target_month
        except (IndexError, ValueError):
            return False

    monthly = list(filter(is_target_month, transactions))
    # Только расходы
    expenses = list(filter(lambda t: float(t.get("Сумма операции", 0)) < 0, monthly))

    # Для каждой траты: округляем вверх до кратного limit, считаем разницу
    def calc_savings(txn: dict[str, Any]) -> float:
        amount = abs(float(txn.get("Сумма операции", 0)))
        rounded = math.ceil(amount / limit) * limit
        return rounded - amount

    savings = list(map(calc_savings, expenses))
    total = round(sum(savings), 2)
    logger.info("Итого в Инвесткопилку: %.2f", total)
    return total


def simple_search(transactions: list[dict[str, Any]], query: str) -> str:
    """Поиск транзакций по подстроке в описании или категории.

    Поиск регистронезависимый.

    Args:
        transactions: Список словарей-транзакций.
        query: Строка для поиска.

    Returns:
        JSON-строка со списком найденных транзакций.
    """
    logger.info("Простой поиск: '%s'", query)
    pattern = re.compile(re.escape(query), re.IGNORECASE)

    def matches(txn: dict[str, Any]) -> bool:
        description = str(txn.get("Описание", ""))
        category = str(txn.get("Категория", ""))
        return bool(pattern.search(description) or pattern.search(category))

    result = list(filter(matches, transactions))
    logger.info("Найдено %d транзакций", len(result))
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


def search_phone_numbers(transactions: list[dict[str, Any]]) -> str:
    """Поиск транзакций, содержащих мобильные номера телефонов в описании.

    Поддерживаемые форматы:
    - ``+7 XXX XXX-XX-XX``
    - ``+7 (XXX) XXX-XX-XX``
    - ``8XXXXXXXXXX``

    Args:
        transactions: Список словарей-транзакций.

    Returns:
        JSON-строка со списком транзакций, содержащих номера телефонов.
    """
    logger.info("Поиск транзакций с телефонными номерами")
    phone_pattern = re.compile(
        r"(\+7\s*[\(\s]?\d{3}[\)\s]*[\s-]?\d{2,3}[\s-]?\d{2}[\s-]?\d{2})"
        r"|"
        r"(8\d{10})"
    )

    def has_phone(txn: dict[str, Any]) -> bool:
        description = str(txn.get("Описание", ""))
        return bool(phone_pattern.search(description))

    result = list(filter(has_phone, transactions))
    logger.info("Найдено %d транзакций с номерами телефонов", len(result))
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


def search_personal_transfers(transactions: list[dict[str, Any]]) -> str:
    """Поиск переводов физическим лицам.

    Транзакция считается переводом физлицу, если:
    - категория ``Переводы``
    - описание содержит имя и первую букву фамилии с точкой (например, ``Валерий А.``)

    Args:
        transactions: Список словарей-транзакций.

    Returns:
        JSON-строка со списком переводов физлицам.
    """
    logger.info("Поиск переводов физическим лицам")
    # Паттерн: слово из кириллических букв + пробел + одна заглавная буква + точка
    name_pattern = re.compile(r"^[А-ЯЁа-яё]+\s[А-ЯЁ]\.$")

    def is_personal_transfer(txn: dict[str, Any]) -> bool:
        category = str(txn.get("Категория", ""))
        description = str(txn.get("Описание", "")).strip()
        return category == "Переводы" and bool(name_pattern.match(description))

    result = list(filter(is_personal_transfer, transactions))
    logger.info("Найдено %d переводов физлицам", len(result))
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)
