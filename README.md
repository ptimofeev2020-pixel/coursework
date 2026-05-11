# Курсовая работа — Анализ банковских транзакций

Приложение для анализа банковских операций из Excel-файла.
Генерирует JSON-ответы для веб-страниц, предоставляет сервисы
поиска и аналитики, формирует отчёты по тратам.

## Установка

```bash
git clone <url>
cd coursework

# Установка зависимостей
poetry install --with lint,test
```

## Структура проекта

```
src/
├── __init__.py
├── main.py           # точка входа
├── utils.py          # чтение данных из Excel и настроек
├── views.py          # JSON-ответы для страниц «Главная» и «События»
├── reports.py        # отчёты по тратам + декоратор записи в файл
├── services.py       # сервисы: кешбэк, копилка, поиск
data/
├── operations.xlsx   # данные о банковских операциях
tests/
├── test_utils.py
├── test_views.py
├── test_reports.py
├── test_services.py
user_settings.json    # настройки валют и акций
```

## Возможности

### Веб-страницы (модуль `views`)

#### `main_page(date_str)`
Генерирует JSON для главной страницы. Принимает строку даты в формате `YYYY-MM-DD HH:MM:SS`.

Возвращает:
- приветствие (утро/день/вечер/ночь),
- информацию по картам (последние 4 цифры, сумма расходов, кешбэк),
- топ-5 транзакций по сумме,
- курсы валют (из `user_settings.json`),
- цены акций S&P500 (из `user_settings.json`).

```python
from src.views import main_page

result = main_page("2021-12-31 14:00:00")
```

#### `events_page(date_str, period="M")`
Генерирует JSON для страницы событий с расходами и поступлениями.

Параметр `period`: `W` (неделя), `M` (месяц), `Y` (год), `ALL` (все данные).

Возвращает:
- расходы: общая сумма, топ-7 категорий + «Остальное», переводы и наличные,
- поступления: общая сумма, категории,
- курсы валют и цены акций.

```python
from src.views import events_page

result = events_page("2021-12-31 14:00:00", "M")
```

### Сервисы (модуль `services`)

#### `cashback_categories(data, year, month)`
Анализирует выгодные категории повышенного кешбэка за указанный месяц.
Возвращает JSON с топ-3 категориями.

#### `investment_bank(month, transactions, limit)`
Рассчитывает сумму для «Инвесткопилки» через округление трат.
Параметр `limit` — шаг округления (10, 50 или 100).

#### `simple_search(transactions, query)`
Поиск транзакций по подстроке в описании или категории. Регистронезависимый.

#### `search_phone_numbers(transactions)`
Поиск транзакций с мобильными номерами телефонов в описании.

#### `search_personal_transfers(transactions)`
Поиск переводов физическим лицам (категория «Переводы», описание вида «Имя Ф.»).

### Отчёты (модуль `reports`)

Все функции-отчёты обёрнуты декоратором `@report_to_file()`, который записывает результат в файл.

#### `spending_by_category(transactions, category, date=None)`
Траты по заданной категории за последние 3 месяца.

#### `spending_by_weekday(transactions, date=None)`
Средние траты по дням недели за последние 3 месяца.

#### `spending_by_workday(transactions, date=None)`
Средние траты в рабочий и выходной день за последние 3 месяца.

## Настройки

Файл `user_settings.json`:

```json
{
  "user_currencies": ["USD", "EUR"],
  "user_stocks": ["AAPL", "AMZN", "GOOGL", "MSFT", "TSLA"]
}
```

API-ключи задаются в `.env` (см. `.env_template`):

```
API_KEY_CURRENCY=your_api_key_here
API_KEY_STOCKS=your_api_key_here
```

## Тестирование

```bash
# Все тесты
poetry run pytest

# С покрытием
poetry run pytest --cov=src --cov-report=term-missing

# HTML-отчёт
poetry run pytest --cov=src --cov-report=html
```

## Линтинг

```bash
poetry run flake8 src tests
poetry run mypy src
poetry run isort --check src tests
poetry run black --check src tests
```
