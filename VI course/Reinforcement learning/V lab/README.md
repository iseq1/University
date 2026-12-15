# Лабораторная работа № 5 — Использование нейронных сетей для аппроксимации функции оценки

Исследование нейросетевой аппроксимации Q-функции в стандартной среде Gymnasium. Проект реализует DQN самостоятельно, без готовых RL-агентов. Результаты появляются только после запуска пользователем.

## Алгоритм и архитектуры

DQN использует ε-жадный выбор действий, Replay Buffer, Online Network, Target Network, Huber Loss и Adam. Вход — четыре компонента состояния, выход — два Q-значения. Softmax отсутствует. `terminated` отключает bootstrap, `truncated` только завершает эпизод. Максимум — 500 шагов.

| Имя | Слои | Параметры |
|---|---|---:|
| linear | 4 → 2 | 10 |
| small | 4 → 32 → 2 | 226 |
| medium | 4 → 64 → 64 → 2 | 4610 |
| deep | 4 → 128 → 128 → 64 → 2 | 25538 |

Числа рассчитаны аналитически; программа считает параметры автоматически. Скрытые слои используют ReLU. Новую архитектуру можно добавить в словарь `ARCHITECTURES` в `src/plugins/networks.py` и список конфигурации.

## Структура

- `src/plugins` — сети и агенты; 
- `src/core` — среда, буфер, обучение, оценка.
- `src/experiments` — сценарии; 
- `src/plotting` — графики и сводки; 
- `src/utils` — вспомогательные функции.
- `src/main.py` — CLI; 
- `configs` — настройки; 
- `tests` — unit-тесты;
- `docs` — план исследования; 
- `ci` — зависимости;
- `results` — результаты.

## Установка (Windows PowerShell)

Распакуйте архив и откройте PowerShell в каталоге `cartpole_q_learning`.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r ci/requirements.txt
```

Если PowerShell блокирует активацию, можно использовать `.\.venv\Scripts\python.exe` вместо `python` без активации.

Для CUDA установите подходящую сборку PyTorch по инструкции https://pytorch.org/get-started/locally/ (Windows, Pip, Python, CUDA, совместимая с драйвером NVIDIA), затем остальные зависимости из requirements. Проверка доступности CUDA пользователем:

```powershell
python -c "import torch; print(torch.cuda.is_available())"
```

`--device auto` выбирает CUDA при доступности, иначе CPU. `--device cpu` и `--device cuda` переопределяют выбор. Для маленьких MLP CPU может быть быстрее из-за накладных расходов GPU. Сравнивайте время на одном устройстве. Точные версии установленных пакетов можно сохранить командой `python -m pip freeze > environment.txt`.

## Запуск

```powershell
# Проверочный запуск (отдельный каталог results_quick)
python -m src.main --experiment architectures --config configs/quick.json
# Unit-тесты
python -m pytest -q
# Основной эксперимент
python -m src.main --experiment architectures
# Все исследования
python -m src.main --experiment all
# Дополнительные исследования
python -m src.main --experiment episode-budget
python -m src.main --experiment learning-rate
python -m src.main --experiment epsilon-decay
# Одна архитектура (все seed из конфигурации)
python -m src.main --experiment train --architecture medium
```

В режиме `all` бюджетный эксперимент автоматически использует результаты первого. Для отдельного повторного анализа укажите существующую сессию (замените `SESSION` на имя каталога):

```powershell
python -m src.main --experiment episode-budget --source results/SESSION
python -m src.main --plot-only --session results/SESSION
python -m src.main --plot-only
python -m src.main --evaluate --checkpoint results/SESSION/architectures/medium/seed_42/episode_500.pt
python -m src.main --demo --checkpoint results/SESSION/architectures/medium/seed_42/episode_500.pt
```

Для результатов quick используйте `--config configs/quick.json`. Режим оценки загружает настройки из checkpoint; демо показывает один эпизод. Веса предназначены для оценки, не для точного возобновления обучения (optimizer и replay не сериализуются).

## Исследования

1. Архитектуры: четыре сети, три seed, фиксированные 500 эпизодов, случайный baseline.
2. Бюджет: оценки после 50, 100, 200, 300, 500 эпизодов; при отдельном запуске без `--source` обучается один агент на архитектуру и seed до максимума.
3. Learning rate: 0.0001, 0.0005, 0.001, 0.005 (Medium).
4. Epsilon decay: 0.990, 0.995, 0.999 (Medium).

Все настройки находятся в JSON. Быстрый режим нужен только для проверки работоспособности, не для научных выводов. В полном режиме дополнительные исследования повторно обучают варианты с базовыми гиперпараметрами; повторное использование предусмотрено именно для бюджета. Оценочные seed одинаковы для всех моделей и отделены от обучающих. Контрольные оценки не влияют на обучение и выбор весов.

## Результаты

Каждый запуск создаёт `results/<SESSION>/<experiment>/<label>/seed_<seed>/`: `config.json`, `history.csv`, `episode_N.pt`, `eval_N.csv`, `metrics_N.json`, `metrics.json`. История сохраняется каждые 10 эпизодов и в контрольных точках. JSON содержит метрики оценки и обучающих эпизодов, время собственно обучения (без оценки и записи), число шагов и статус сходимости. `loss` — средняя потеря по обновлениям за эпизод, отсутствует до warm-up. Случайный baseline хранится в `architectures/random/`. `analysis/` содержит PNG, CSV и `summary.md`. Бюджет сохраняется в `budget.csv`. Сессии не перезаписываются.

Std в итоговой таблице — вариативность средних оценочных наград между seed (ddof=0), а `reward_std` — разброс эпизодов внутри оценки. Успех — достижение 500 шагов, сходимость — первое полное окно из 50 обучающих эпизодов со средней наградой ≥475. Недостижение сохраняется как null и false. Награда и длина эпизода численно совпадают. Сходимость не гарантирует оптимальность; фиксированный бюджет отрабатывается полностью.

Полная битовая воспроизводимость между устройствами, драйверами и версиями библиотек не гарантируется. Для сопоставления используйте одну конфигурацию, устройство и версии библиотек. Подробности — `docs/research_plan.md`.

**Статус поставки:** код, обучение и тесты не запускались. Результатов экспериментов в архиве нет.
