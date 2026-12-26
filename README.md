# provider-lab

Лабораторный стенд для производственной практики ПМ.11: база данных интернет-провайдера на PostgreSQL, проверка ограничений и аудит платежей, а также тестовая почтовая среда Mailpit.

## Состав проекта

- `compose.yaml` — запуск PostgreSQL и Mailpit через Docker Compose.
- `01_schema.sql` — схема базы данных, таблицы, представление, процедура оплаты, триггер аудита и тестовые данные.
- `02_inspect.sql` — просмотр ограничений и итогового отчёта.
- `check.py` — автоматизированные проверки базы данных и отправка тестового письма.

## Требования

- Docker Desktop с Docker Compose
- Python 3
- Git (для работы с репозиторием)

## Запуск

В терминале из папки проекта выполните:

```bash
docker compose up -d
python check.py
```

## Проверка

- PostgreSQL: `127.0.0.1:55432`
- Mailpit UI: http://127.0.0.1:8025

Для просмотра результатов SQL-проверок:

```bash
docker compose exec -T db psql -U postgres -d provider_lab -f /dev/stdin < 02_inspect.sql
```

Откройте Mailpit UI в браузере по адресу http://127.0.0.1:8025, чтобы увидеть тестовое письмо.

## Остановка

```bash
docker compose down
```

Чтобы также удалить сохранённые данные PostgreSQL:

```bash
docker compose down -v
```

**Внимание:** пароль PostgreSQL `postgres` используется только для локального учебного стенда. Не используйте эти настройки в production-среде.

## Загрузка на GitHub

Если проект ещё не связан с удалённым репозиторием:

```bash
git init
git add .
git commit -m "Initial commit: provider-lab stand"
git branch -M main
git remote add origin https://github.com/Deviilclown/provider-lab.git
git push -u origin main
```
