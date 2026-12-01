# Интеграция интерфейса Steam

Запуск из корня проекта в PowerShell (с активным окружением):

```powershell
$env:PYTHONPATH = (Get-Location).Path
python -m uvicorn src.backend.api.main:app --host 127.0.0.1 --port 8000
```

Во втором терминале:

```powershell
$env:PYTHONPATH = (Get-Location).Path
python -m streamlit run src/frontend/app.py
```

Используйте существующий .env и БД из своей рабочей копии. В чистой копии создайте .env из .env.example и настройте Steam, LLM, БД, Redis и Qdrant. Запустите инфраструктуру отдельно, если необходимо: `docker compose up -d postgres redis qdrant`. Streamlit: http://localhost:8501; Swagger: http://localhost:8000/docs.

## Изменения
- Перенесены CSS, тема, HTML-карточки, графики и перевод статистики из предоставленного проекта коллеги; прямой синхронный клиент не перенесён.
- Новый SteamPassportService и POST /api/v1/steam/passport; существующий /steam/profile сохранён.
- SteamGateway: значки, баны, схема игры, достижения, глобальная редкость, статистика и магазин; снят лимит 10 недавних игр.
- Генерация через существующий /api/v1/generate с нормализованным профилем; текст экранируется и отображается под XP. Отдельная кнопка позволяет смотреть Steam без LLM.
- Retrieval: POST /api/v1/retrieval/search использует существующий гибридный поиск; вкладка показывает источники генерации и ручной поиск.
- Верхняя навигация: аккаунт, паспорт, база знаний, HITL, оценка, логи, мониторинг. Пакетная генерация сохранена. Оценка использует Altair вместо отсутствующего Plotly.
- Исправлены пути Dockerfile и Celery include, добавлен .dockerignore. Poetry lock сохранён; Altair и pandas уже присутствуют в нём как зависимости Streamlit.
- Не включены .env, локальная SQLite БД, логи и кэши; сохраните их из исходного проекта. Старые кэшированные профили обновите кнопкой обновления Steam.

## Проверки
Компиляция Python и две изолированные проверки HTML выполнены. Полный pytest остановился при импорте из-за отсутствующего bcrypt в окружении проверки. Streamlit, Docker и реальные запросы Steam/LLM не проверены. Для верхней навигации используется Streamlit из lock-файла (1.65.0).
