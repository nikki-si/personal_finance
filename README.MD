# Система управления личными финансами

## Назначение
Приложение для учёта личных расходов и контроля бюджета. Развитие проекта:
- ПР3 — консольное приложение;
- ПР5 — веб-интерфейс на Django;
- ПР6 — шаблоны Django;
- ПР7 — база данных SQLite;
- ПР9 — Django ORM;
- ПР10 — административная панель и Debug Toolbar.

## Используемые технологии
- Python 3
- Django 5.2
- Django ORM
- Django Template Language (DTL)
- HTML5, CSS3, JavaScript
- Bootstrap 5.3
- SQLite (`db.sqlite3` — рабочая база ORM, `data/finance.sqlite` — исходная база ПР7)
- `sqlite3` (стандартная библиотека Python)
- django-debug-toolbar
- pytest, flake8

## Предметная область
Учёт финансовых операций (расходов). Каждая транзакция имеет сумму, категорию и описание. Категории хранятся в отдельной таблице.

## Основные сущности
- **Category** — категория расхода (`id`, `name`).
- **Transaction** — операция (`id`, `amount`, `category`, `description`, `created_at`).

## Модели (ПР9)
- **Category** — категория расхода: `id`, `name`.
- **Transaction** — операция: `id`, `amount` (Decimal), `category` (FK → Category), `description`, `created_at`.

## Связи
`Transaction.category` → `Category` (`on_delete=PROTECT`, `related_name="transactions"`).

## Административная панель (ПР10)
- Настроены `CategoryAdmin` и `TransactionAdmin` с `list_display`, `list_filter`, `search_fields`, `list_editable`, `readonly_fields`, `date_hierarchy`.
- Для категорий добавлен `TransactionInline` — транзакции видны в карточке категории.
- Добавлено массовое действие `mark_description_empty`.

## Анализ SQL (ПР10)
- Подключён `django-debug-toolbar`.
- `select_related("category")` в view-функциях — устранена проблема N+1.

## База данных (ПР7)
### Структура
- `categories` — категории: `id INTEGER PRIMARY KEY`, `name TEXT NOT NULL`.
- `transactions` — транзакции: `id INTEGER PRIMARY KEY`, `amount REAL NOT NULL`, `category_id INTEGER NOT NULL`, `description TEXT`, внешний ключ `category_id → categories.id`.

### Файлы
- `sql/schema.sql` — создание таблиц.
- `sql/queries.sql` — 12 SQL-запросов (SELECT, WHERE, JOIN, COUNT, SUM, AVG, GROUP BY, HAVING, MAX).
- `db/database.py` — подключение к SQLite, `PRAGMA foreign_keys = ON`.
- `db/import_json.py` — импорт данных из `data/transactions.json` в SQLite.
- `data/finance.sqlite` — исходная база данных.

### Импорт данных из JSON в SQLite
```bash
python -m db.import_json

```

## ПР13. Представления на основе классов

- Главная использует `TemplateView`, список расходов — `ListView`, карточка — `DetailView`.
- Формы на базе `CreateView` и `UpdateView` сохраняют поддержку изображений чеков.
- Примесь `DataMixin` задаёт заголовки и размер страницы. Список выводит по пять записей,
  сохраняет фильтры по поиску, категории, дате и сортировку в ссылках пагинации.
- Подтверждение на прежнем адресе `/transactions/<id>/delete/` переносит расход
  в архив только по POST с CSRF-токеном. Запись видна в админ-панели.
- Для локального запуска установите зависимости через `python -m pip install -r requirements.txt`,
  затем выполните `python manage.py migrate` и `python manage.py runserver`.
