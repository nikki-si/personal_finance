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

## ПР14. Пользователи и доступ

- Регистрация, вход, выход по POST и редактирование профиля вынесены в приложение
  `users`. Логин в профиле доступен для просмотра. Django хеширует пароли.
- Для восстановления пароля используется файловая почта. После запроса откройте
  новое письмо в локальной папке `sent_emails/` и перейдите по ссылке из письма.
- Список, карточки, формы, архивирование и изображения чеков защищены авторизацией.
  Владелец расхода подставляется на сервере. Прямой адрес чужой записи даёт 404.
  Страницы статистики доступны гостям с пустыми результатами и показывают только
  собственные расходы вошедшему пользователю.
- Группа «Менеджеры расходов» даёт разрешения просмотра, изменения и архивирования
  в админ-панели. Её можно настроить в разделе «Группы» или создать командой
  `python manage.py setup_finance_manager --username ЛОГИН`. Для входа в админ-панель
  также нужен статус сотрудника. Права группы не меняют доступ к чужим личным страницам.

### Переход с базы ПР13 или более ранней версии

Сделайте копию `db.sqlite3` при остановленном сервере. Если у базы уже применена
миграция `admin.0001_initial` и ещё не применена `users.0001_initial`, выполните:

```bash
python manage.py migrate users 0001 --settings=finance_site.legacy_auth_settings
python manage.py migrate
```

Первая команда регистрирует миграцию пользователя со старой настройкой
аутентификации. Новая модель использует прежнюю таблицу `auth_user`, поэтому
аккаунты и хеши паролей сохраняются. Новую базу сразу создавайте обычной командой
`python manage.py migrate`.

Расходы, сохранённые до ПР14, видны администратору. Поле владельца можно заполнить
по отдельности в админ-панели. Если все расходные записи без владельца
принадлежат одной учётной записи, выполните
`python manage.py assign_legacy_transactions ЛОГИН`.
Для импорта из SQLite укажите владельца в
`python manage.py import_from_sqlite --owner ЛОГИН`.

## ПР15. Автоматизированное тестирование

После установки зависимостей из `requirements.txt` выполните:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
pytest -v
pytest transactions/tests -v
pytest -k 'foreign or password_reset' -v
pytest transactions/tests/test_views.py::test_list_paginates_and_preserves_filters -v
```

Модуль настроек задаёт `pytest.ini`. Общие фикстуры в `conftest.py` создают
пользователей, категории и расходы для отдельных тестов. Django создаёт тестовую
базу. Тестовые письма и чеки записываются во временные каталоги pytest.
