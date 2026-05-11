"""Главный модуль проекта — точка входа."""

from src.views import events_page, main_page


def main() -> None:
    """Основная функция проекта.

    Демонстрирует работу модулей views, services и reports.
    """
    # Пример вызова страницы «Главная»
    result = main_page("2021-12-31 16:00:00")
    print("=== Главная страница ===")
    print(result)

    # Пример вызова страницы «События»
    events = events_page("2021-12-31 16:00:00", "M")
    print("\n=== Страница событий ===")
    print(events)


if __name__ == "__main__":
    main()
