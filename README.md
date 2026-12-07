# HR-портал компании

Система автоматизации процесса найма персонала: публикация вакансий, приём откликов от кандидатов, обработка откликов HR-специалистами и уведомление сторон о событиях в режиме реального времени.

## Архитектура

```
Клиент (браузер / Postman / Swagger)
        │
        ├── HTTP/REST ──────────────┐
        │                           ▼
        └── WebSocket ──────► FastAPI
                                    │
                                    ▼
                              PostgreSQL
```

- **Слои**: routers → crud → models/database
- **Безопасность**: JWT + RBAC + bcrypt
- **Надёжность**: pg_dump для бэкапов

### ER-диаграмма

- `users` (id, email, hashed_password, role, created_at)
- `vacancies` (id, title, description, hr_id, created_at)
- `applications` (id, vacancy_id, candidate_id, status, created_at)

## Технологии

- Backend: Python 3.11, FastAPI, SQLAlchemy, PostgreSQL
- Auth: JWT (python-jose), bcrypt (passlib)
- Real-time: WebSocket
- Frontend: минимальный HTML/JS (статические файлы)
- Тесты: pytest + TestClient
- Контейнеризация: Docker + docker-compose

## Быстрый запуск (Docker — рекомендуется)

```bash
# 1. Клонировать / перейти в папку проекта
cd hr-portal

# 2. Запустить
docker compose up --build

# Сервер доступен на http://localhost:8000
# Swagger: http://localhost:8000/docs
# Фронт:   http://localhost:8000/static/index.html
```

Админ создаётся автоматически:

- Email: `admin@hrportal.local`
- Пароль: `admin123`

## Локальный запуск (без Docker)

```bash
# 1. Установить PostgreSQL, создать БД
createdb hrportal
# или через psql

# 2. Виртуальное окружение
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Переменные окружения
export DATABASE_URL=postgresql+psycopg://hruser:hrpass@localhost:5432/hrportal
export SECRET_KEY=super-secret-key-change-me-in-production-2026

# 4. Запуск
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
