"""Утилиты для чтения данных о банковских операциях."""

import json
import logging
import os
from typing import Any

import pandas as pd

logger = logging.getLogger("utils")
logger.setLevel(logging.DEBUG)

_log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(_log_dir, exist_ok=True)
_fh = logging.FileHandler(os.path.join(_log_dir, "utils.log"), mode="w", encoding="utf-8")
_fh.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
logger.addHandler(_fh)


def read_excel(path: str) -> pd.DataFrame:
    """Читает Excel-файл с операциями и возвращает DataFrame.

    Args:
        path: Путь до Excel-файла.

    Returns:
        DataFrame с транзакциями.
    """
    logger.info("Открываю файл %s", path)
    try:
        df: pd.DataFrame = pd.read_excel(path)
        logger.info("Успешно прочитано %d строк из %s", len(df), path)
        return df
    except Exception as exc:
        logger.error("Ошибка чтения файла %s: %s", path, exc)
        return pd.DataFrame()


def read_user_settings(path: str = "user_settings.json") -> dict[str, Any]:
    """Читает пользовательские настройки из JSON-файла.

    Args:
        path: Путь до JSON-файла настроек.

    Returns:
        Словарь с настройками пользователя.
    """
    logger.info("Читаю настройки из %s", path)
    try:
        with open(path, encoding="utf-8") as f:
            settings: dict[str, Any] = json.load(f)
        logger.info("Настройки загружены: %s", settings)
        return settings
    except Exception as exc:
        logger.error("Ошибка чтения настроек %s: %s", path, exc)
        return {"user_currencies": [], "user_stocks": []}


def get_transactions_list(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Преобразует DataFrame в список словарей.

    Args:
        df: DataFrame с транзакциями.

    Returns:
        Список словарей-транзакций.
    """
    return df.to_dict(orient="records")  # type: ignore[return-value]
