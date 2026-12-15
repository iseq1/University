# Лабораторная работа № 5
## Исследование методов Q-обучения с помощью аппроксимации функции оценки состояний и действий

**Выполнил:** Миронов Е. П.

## 1. Цель работы

Исследовать получение стратегии управления в среде CartPole-v1 с помощью алгоритма Deep Q-Network (DQN). Сравнить четыре архитектуры нейронных сетей, оценить влияние продолжительности обучения, скорости обучения и интенсивности исследования среды на качество стратегии, устойчивость результатов и вычислительные затраты.

## 2. Описание среды и метода

CartPole-v1 — задача удержания стержня в вертикальном положении за счёт перемещения тележки. Состояние представлено четырьмя вещественными величинами: координатой и скоростью тележки, углом наклона стержня и его угловой скоростью. Доступны два действия: перемещение влево (0) и вправо (1). За каждый шаг начисляется +1; эпизод ограничен 500 шагами. Среда завершает эпизод при выходе тележки за пределы ±2,4 или наклоне стержня более ±12°; достижение лимита шагов является отдельным условием (`truncated`). Поэтому награда и длина эпизода численно совпадают.

В отличие от табличного Q-обучения, DQN аппроксимирует функцию Q(s,a) нейронной сетью. На вход подаётся состояние, на выходе получаются две оценки ожидаемой дисконтированной награды. Выходной слой линейный, без Softmax.

При обучении используется ε-жадная стратегия: с вероятностью ε выбирается случайное действие, иначе — действие с максимальным Q. Переходы сохраняются в Replay Buffer, из которого случайно выбираются мини-батчи. Целевая сеть периодически копирует веса основной сети и остаётся фиксированной между обновлениями.

Целевое значение Беллмана:

$$y = r + \gamma (1 - d) \max_{a'} Q_{target}(s',a'),$$

где d равно 1 только при `terminated`. При `truncated` будущая оценка сохраняется, поскольку ограничение времени не является истинным терминальным состоянием. Ошибка между предсказанием основной сети и целевым значением минимизируется с помощью Huber Loss (`SmoothL1Loss`) и Adam. Градиент через целевую сеть не вычисляется.

## 3. Программная реализация

Проект реализован на Python с использованием PyTorch, Gymnasium, NumPy, Pandas и Matplotlib. Алгоритм DQN разработан самостоятельно. Основные компоненты: `src/plugins/networks.py` — архитектуры, `src/plugins/agents.py` — агенты и оптимизация, `src/core/replay_buffer.py` — память переходов, `src/core/trainer.py` — обучение, `src/core/evaluator.py` — оценка, `src/experiments/runner.py` — сценарии исследований, `src/plotting/report.py` — визуализация и агрегация.

### 3.1. Архитектуры сетей

| Архитектура | Слои | Активация скрытых слоёв | Параметры |
| --- | --- | --- | --- |
| Linear | 4 → 2 | — | 10 |
| Small MLP | 4 → 32 → 2 | ReLU | 226 |
| Medium MLP | 4 → 64 → 64 → 2 | ReLU | 4610 |
| Deep MLP | 4 → 128 → 128 → 64 → 2 | ReLU | 25538 |

Число параметров полносвязного слоя с n входами и m выходами равно (n + 1)m. Все архитектуры используют общий алгоритм обучения.

### 3.2. Основные фрагменты кода

**Нейросетевая аппроксимация Q-функции** (`networks.py`):

```python
"""Полносвязные аппроксиматоры Q(s, a)."""
import torch
from torch import nn

ARCHITECTURES = {
    'linear': (),
    'small': (32,),
    'medium': (64, 64),
    'deep': (128, 128, 64),
}


class QNetwork(nn.Module):
    """Вектор состояния отображается в оценки двух действий, не вероятности."""

    def __init__(self, architecture: str) -> None:
        super().__init__()
        widths = (4, *ARCHITECTURES[architecture], 2)
        layers: list[nn.Module] = []
        for index, (left, right) in enumerate(zip(widths, widths[1:])):
            layers.append(nn.Linear(left, right))
            if index < len(widths) - 2:
                layers.append(nn.ReLU())
        self.layers = nn.Sequential(*layers)

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        return self.layers(state)

    @property
    def parameter_count(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)
```

**Расчёт цели Беллмана** (`agents.py`):

```python
def bellman_targets(rewards: torch.Tensor, terminated: torch.Tensor,
                    next_q: torch.Tensor, gamma: float) -> torch.Tensor:
    """Для истинного терминального состояния будущая награда отсутствует."""
    return rewards + gamma * (~terminated).float() * next_q.max(dim=1).values
```

**Оптимизация основной сети** (метод класса `DQNAgent`):

```python
    def optimize(self) -> float | None:
        """Один градиентный шаг по мини-батчу переходов."""
        c = self.config
        if len(self.buffer) < max(c.warmup, c.batch_size):
            return None
        s, a, r, ns, terminal = self.buffer.sample(c.batch_size, self.device)
        predicted = self.online(s).gather(1, a.unsqueeze(1)).squeeze(1)
        # Цель Беллмана не участвует в обратном распространении градиента.
        with torch.no_grad():
            target = bellman_targets(r, terminal, self.target(ns), c.gamma)
        loss = self.loss_fn(predicted, target)
        self.optimizer.zero_grad(set_to_none=True)
        loss.backward()
        self.optimizer.step()
        return float(loss.item())
```

В начале обучения буфер заполняется опытом. После накопления 1000 переходов выполняется один шаг оптимизации на каждый шаг среды. Целевая сеть обновляется через каждые 500 шагов. После эпизода ε уменьшается по правилу `max(epsilon_min, epsilon * epsilon_decay)`. Оценка проводится в отдельной среде с ε = 0, без записи в буфер и изменения весов. Полный код приведён в приложении.

## 4. Методика экспериментов


| Параметр | Значение |
| --- | --- |
| Среда | CartPole-v1 |
| Обучающие эпизоды | 500 / 2000 |
| Эпизоды оценки каждой модели | 100 |
| Seed обучения | 42, 43, 44 |
| Seed оценки | 10000–10099 |
| Learning rate | 0.001 |
| Gamma | 0.99 |
| Размер батча | 64 |
| Replay Buffer | 50000 |
| Warm-up | 1000 |
| ε начальное / минимальное | 1,0 / 0,01 |
| ε decay | 0.995 |
| Обновление Target Network | 500 шагов |
| Окно скользящего среднего | 50 |
| Критерий сходимости | ≥ 475 за последние 50 эпизодов |
| Устройство | CUDA |

Проведено пять исследований: сравнение архитектур на 500 эпизодах (12 обучений), оценка промежуточных моделей без переобучения, изменение learning rate (12 обучений), изменение ε decay (9 обучений), расширенное сравнение архитектур на 2000 эпизодах (12 обучений). Всего 45 запусков обучения. Дополнительно оценена случайная стратегия.

Для каждого запуска вычисляется средняя награда по 100 эпизодам оценки. В таблицах ниже среднее и Std рассчитываются между тремя средними наградами независимых запусков (ddof=0). Доля успеха — доля эпизодов длиной 500 шагов. Сходимость означает первое достижение заданного порога на обучающих эпизодах, а не доказательство оптимальности. Время — накопленное время обучающих эпизодов без промежуточной оценки и сохранения файлов. Бюджет фиксирован в эпизодах, но число шагов и обновлений сети может различаться.

## 5. Результаты экспериментов

### 5.1. Сравнение архитектур при 500 эпизодах

| Архитектура | Награда ± Std | Успех, % | Сходимость | Время, с | Шаги среды (среднее) |
| --- | --- | --- | --- | --- | --- |
| Linear | 9,35 ± 0,00 | 0,00 | 0/3 | 12,91 | 6343 |
| Small MLP | 167,03 ± 73,98 | 0,33 | 0/3 | 148,16 | 48611 |
| Medium MLP | 88,26 ± 45,54 | 0,00 | 0/3 | 109,34 | 32132 |
| Deep MLP | 235,94 ± 187,07 | 33,33 | 0/3 | 125,27 | 33230 |

Случайный агент получил среднюю награду 22,77 (Std по 100 эпизодам — 9,07), медиану 22, максимум 60; успешных эпизодов нет.

**Средняя награда по отдельным seed:**

| Архитектура | Seed 42 | Seed 43 | Seed 44 |
| --- | --- | --- | --- |
| Linear | 9,35 | 9,35 | 9,35 |
| Small MLP | 74,49 | 171,02 | 255,57 |
| Medium MLP | 114,49 | 24,21 | 126,08 |
| Deep MLP | 89,78 | 118,04 | 500,00 |

![Динамика обучения на 500 эпизодах](plots/500_rolling_mean_std.png)

*Рисунок 1 — Скользящее среднее награды и разброс между seed.*

![Итоговая награда](plots/500_mean_reward.png)

*Рисунок 2 — Сравнение итоговой средней награды.*

Deep MLP показала наибольшую среднюю награду (235,94), однако разброс между запусками оказался высоким. При seed 44 модель достигла 500 шагов во всех 100 тестовых эпизодах, тогда как при двух других seed награда не превысила 119. Small MLP превзошла Medium MLP при значительно меньшем количестве параметров. Линейная сеть уступила случайному агенту. Ни один запуск не достиг условного критерия сходимости на обучающих эпизодах.

### 5.2. Влияние продолжительности обучения

Промежуточные модели оценивались без изменения весов. Для серии до 500 эпизодов и расширенной серии использованы одинаковые параметры. Средние награды каждой модели на общих контрольных точках совпали; далее приведены результаты расширенной серии, включая эти контрольные точки.

| Эпизоды | Linear | Small MLP | Medium MLP | Deep MLP |
| --- | --- | --- | --- | --- |
| 50 | 9,40 | 9,38 | 9,77 | 9,87 |
| 100 | 9,94 | 9,38 | 11,01 | 10,12 |
| 200 | 9,35 | 194,37 | 121,86 | 173,00 |
| 300 | 9,35 | 154,80 | 93,66 | 254,95 |
| 500 | 9,35 | 167,03 | 88,26 | 235,94 |
| 1000 | 9,35 | 86,32 | 156,09 | 107,75 |
| 1500 | 9,35 | 180,44 | 206,01 | 167,83 |
| 2000 | 9,35 | 221,33 | 237,03 | 99,13 |

![Зависимость награды от бюджета](plots/budget.png)

*Рисунок 3 — Средняя награда при оценке промежуточных моделей; затенение соответствует ± одному Std между seed, ограниченному диапазоном 0–500.*

На первых 100 эпизодах все модели демонстрируют низкую награду. Между 100 и 200 эпизодами качество нелинейных сетей существенно возрастает. После этого наблюдаются колебания: Deep MLP достигает максимальной средней награды на 300 эпизодах, Medium MLP улучшает результат после 500 эпизодов. Продолжение оптимизации не гарантирует монотонного улучшения стратегии.

### 5.3. Влияние скорости обучения

Исследование проведено на Medium MLP при 500 эпизодах. Остальные настройки фиксированы.

| Значение | Награда ± Std | Время, с |
| --- | --- | --- |
| 0.0001 | 129,08 ± 28,84 | 110,81 |
| 0.0005 | 90,85 ± 7,78 | 132,47 |
| 0.001 | 88,26 ± 45,54 | 129,78 |
| 0.005 | 85,66 ± 2,43 | 84,06 |

![Влияние learning rate](plots/learning-rate.png)

*Рисунок 4 — Влияние скорости обучения на итоговую награду.*

Наибольшая средняя награда получена при LR = 0,0001 (129,08 против 88,26 при базовом LR = 0,001). Уменьшение скорости обучения могло способствовать более плавному изменению весов. При LR = 0,005 разброс минимален, однако средняя награда ниже. Ни одна конфигурация не достигла критерия сходимости и не дала эпизодов длиной 500 при оценке.

### 5.4. Влияние скорости уменьшения ε

Использована Medium MLP, 500 эпизодов, LR = 0,001.

| Значение | Награда ± Std | Время, с |
| --- | --- | --- |
| 0.99 | 122,91 ± 43,05 | 173,87 |
| 0.995 | 88,26 ± 45,54 | 103,40 |
| 0.999 | 86,26 ± 12,45 | 38,04 |

![Влияние epsilon decay](plots/epsilon-decay.png)

*Рисунок 5 — Влияние интенсивности исследования среды.*

После 500 эпизодов ε составляет приблизительно 0,01, 0,082 и 0,606 при decay 0,990, 0,995 и 0,999 соответственно. Наибольшая средняя награда получена при decay 0,990 (122,91). Быстрое уменьшение ε в рамках ограниченного бюджета позволяет чаще использовать найденную стратегию, хотя чрезмерно раннее прекращение исследования может ухудшить обучение. При decay 0,999 случайные действия остаются преобладающими даже к концу обучения. Критерий сходимости не достигнут ни в одном запуске; успешных тестовых эпизодов нет.

### 5.5. Расширенное сравнение на 2000 эпизодах

Все базовые гиперпараметры сохранены, изменён только бюджет обучения и добавлены контрольные точки.

| Архитектура | Награда ± Std | Успех, % | Сходимость | Время, с | Шаги среды (среднее) |
| --- | --- | --- | --- | --- | --- |
| Linear | 9,35 ± 0,00 | 0,00 | 0/3 | 49,69 | 20496 |
| Small MLP | 221,33 ± 197,85 | 33,33 | 2/3 | 773,72 | 245935 |
| Medium MLP | 237,03 ± 186,32 | 35,33 | 2/3 | 730,83 | 219127 |
| Deep MLP | 99,13 ± 61,86 | 0,00 | 0/3 | 944,55 | 219725 |

**Средняя награда по отдельным seed:**

| Архитектура | Seed 42 | Seed 43 | Seed 44 |
| --- | --- | --- | --- |
| Linear | 9,35 | 9,35 | 9,35 |
| Small MLP | 103,84 | 500,00 | 60,16 |
| Medium MLP | 119,98 | 91,10 | 500,00 |
| Deep MLP | 72,46 | 40,32 | 184,62 |

| Архитектура | 500 эпизодов | 2000 эпизодов | Изменение, % |
| --- | --- | --- | --- |
| Linear | 9,35 | 9,35 | 0,00 |
| Small MLP | 167,03 | 221,33 | 32,51 |
| Medium MLP | 88,26 | 237,03 | 168,56 |
| Deep MLP | 235,94 | 99,13 | -57,98 |

![Динамика обучения на 2000 эпизодах](plots/2000_rolling_mean_std.png)

*Рисунок 6 — Скользящее среднее награды расширенного эксперимента.*

![Доля успешных эпизодов](plots/2000_success_rate.png)

*Рисунок 7 — Доля эпизодов длиной 500 шагов.*

Наибольшую итоговую награду получила Medium MLP (237,03). Small MLP близка к ней (221,33). Deep MLP, лидировавшая на 500 эпизодах, снизила результат до 99,13. Small MLP при seed 43 и Medium MLP при seed 44 получили 500 во всех тестовых эпизодах. Высокий разброс свидетельствует о зависимости качества от случайной инициализации и траектории обучения.

### 5.6. Сходимость и вычислительные затраты

Первое достижение порога 475 за последние 50 обучающих эпизодов зафиксировано в четырёх запусках расширенного исследования:

| Архитектура | Seed | Эпизод достижения | Итоговая награда |
| --- | --- | --- | --- |
| Small MLP | 43 | 703 | 500,00 |
| Small MLP | 44 | 658 | 60,16 |
| Medium MLP | 43 | 932 | 91,10 |
| Medium MLP | 44 | 1898 | 500,00 |

Small MLP достигала порога в среднем на 680,5 эпизода среди двух успешных запусков, Medium MLP — на 1415-м. При этом Small MLP с seed 44 после первого достижения порога завершила обучение с тестовой наградой 60,16. Аналогичное снижение наблюдается у Medium MLP с seed 43. Первое достижение порога не является гарантией сохранения стратегии.

![Время обучения](plots/2000_training_seconds.png)

*Рисунок 8 — Среднее время обучения архитектур.*

Small MLP содержит в 113 раз меньше параметров, чем Deep MLP, и при 2000 эпизодах обеспечивает большую среднюю награду. Время обучения определяется не только размером сети: Small MLP совершила в среднем 245 935 шагов против 219 127 у Medium MLP. Линейная сеть быстрее остальных, но главным образом из-за коротких эпизодов и малого числа обновлений. Поэтому минимальное время не означает высокую эффективность решения задачи.

![Функция потерь](plots/2000_loss.png)

*Рисунок 9 — Динамика Huber Loss в ходе обучения.*

![Динамика epsilon](plots/2000_epsilon.png)

*Рисунок 10 — Уменьшение вероятности случайного действия.*

Значения функции потерь характеризуют ошибку относительно текущей цели Беллмана, которая сама изменяется при обновлении целевой сети. Поэтому низкая ошибка не обязательно соответствует высокой награде. К концу расширенного обучения ε достигает 0,01, но деградация отдельных стратегий сохраняется.

## 6. Обсуждение результатов и ограничения

Нелинейные сети в исследованных условиях способны решать задачу CartPole-v1. Линейная аппроксимация с выбранным алгоритмом и гиперпараметрами не справилась с задачей, но это не доказывает невозможность линейного управления CartPole вообще. Увеличение глубины и ширины сети не обеспечило монотонного прироста награды.

Колебания качества DQN могут быть связаны с изменением распределения опыта в буфере, переоценкой Q-значений при операции максимума и изменением целевых значений. Эти механизмы являются возможными объяснениями, а не экспериментально установленными причинами. Для их проверки потребовались бы отдельные исследования.

Сравнение основано на трёх обучающих seed, поэтому результаты имеют описательный характер и не позволяют утверждать статистическую значимость различий. Глубина и ширина менялись совместно, их индивидуальное влияние не выделено. Бюджет в эпизодах не гарантирует равенства числа градиентных обновлений. Повторное использование одинаковых seed оценки помогает сравнить модели в одинаковых условиях, но для окончательной проверки подобранных гиперпараметров потребовался бы новый набор оценочных seed. Совместное использование LR = 0,0001 и decay = 0,990 не исследовалось.

## 7. Заключение

В ходе лабораторной работы реализован алгоритм DQN с нейросетевой аппроксимацией Q-функции и проведено сравнение четырёх архитектур в среде CartPole-v1. Выполнены исследования влияния продолжительности обучения, скорости обучения и параметров ε-жадной стратегии.

При 500 эпизодах наибольшую среднюю награду показала Deep MLP (235,94), при 2000 эпизодах — Medium MLP (237,03). Расширение бюджета позволило четырём запускам впервые достичь условного критерия сходимости, но не обеспечило устойчивого сохранения стратегии. Отдельные модели Small, Medium и Deep MLP достигли максимально возможной награды при независимой оценке. На Medium MLP при 500 эпизодах наилучшие средние результаты среди отдельно исследованных значений получены при LR = 0,0001 и ε decay = 0,990.

Таким образом, качество нейросетевого Q-обучения определяется не только сложностью аппроксиматора, но и гиперпараметрами, бюджетом и случайной инициализацией. Получена работоспособная реализация, способная находить эффективные стратегии, однако устойчивое решение задачи при всех инициализациях не достигнуто.

## 8. Источники экспериментальных данных

- `results.zip` — сессия `20261212_102258_0a098aa8`, базовые эксперименты.
- `20261212_120435_179d2eec.zip` — расширенное сравнение на 2000 эпизодах.
- `cartpole_q_learning_lab5.zip` — исходная программная реализация. После первого запуска пользователь исправлял сохранение CSV в Windows; обновлённый файл `storage.py` отдельно не предоставлялся.

Таблицы составлены по `comparison.csv` и `metrics*.json`; длины историй проверены по `history.csv`. Графики 1–2 и 4–10 взяты из архивов результатов; график 3 построен по сохранённым метрикам контрольных точек. Повторное обучение не проводилось.

## Приложение. Исходный код

Основные модули приведены ниже в исходной редакции предоставленного проекта. Полная версия проекта также включает конфигурации, вспомогательные модули и тесты.

### `src/core/replay_buffer.py`

```python
"""Хранение и случайная выборка переходов."""
from typing import NamedTuple
import random
import numpy as np
import torch


class Transition(NamedTuple):
    state: np.ndarray
    action: int
    reward: float
    next_state: np.ndarray
    terminated: bool
    truncated: bool


class ReplayBuffer:
    """Буфер снижает корреляцию между соседними обучающими примерами."""

    def __init__(self, capacity: int, seed: int) -> None:
        self.data: list[Transition] = []
        self.capacity = capacity
        self.position = 0
        self.rng = random.Random(seed)

    def __len__(self) -> int:
        return len(self.data)

    def add(self, transition: Transition) -> None:
        item = transition._replace(state=transition.state.copy(),
                                   next_state=transition.next_state.copy())
        if len(self.data) < self.capacity:
            self.data.append(item)
        else:
            self.data[self.position] = item
        self.position = (self.position + 1) % self.capacity

    def sample(self, size: int, device: torch.device) -> tuple[torch.Tensor, ...]:
        batch = self.rng.sample(self.data, size)
        s, a, r, ns, terminal, _ = zip(*batch)
        # truncated намеренно не входит в маску Беллмана.
        return tuple(torch.as_tensor(x, dtype=d, device=device) for x, d in (
            (np.stack(s), torch.float32), (a, torch.long), (r, torch.float32),
            (np.stack(ns), torch.float32), (terminal, torch.bool)))
```

### `src/core/trainer.py`

```python
"""Обучение одного агента и сохранение контрольных точек."""
from dataclasses import asdict
from pathlib import Path
from time import perf_counter
import numpy as np
import torch
from tqdm import trange
from src.config import Config
from src.core.environment import make_env
from src.core.evaluator import evaluate
from src.core.replay_buffer import Transition
from src.plugins.agents import DQNAgent
from src.utils.metrics import episode_metrics
from src.utils.runtime import seed_everything
from src.utils.storage import write_csv, write_json


def train(config: Config, architecture: str, seed: int, device: torch.device,
          directory: Path, experiment: str, label: str) -> dict:
    """Фиксированный бюджет, без досрочного выбора лучшей тестовой модели."""
    directory.mkdir(parents=True, exist_ok=False)
    seed_everything(seed, config.cpu_threads)
    agent = DQNAgent(architecture, config, device, seed)
    metadata = dict(experiment=experiment, label=label, architecture=architecture,
                    seed=seed, device=str(device), config=asdict(config))
    write_json(directory / 'config.json', metadata)
    env = make_env()
    history, rewards = [], []
    steps = 0
    epsilon = config.epsilon_start
    elapsed = 0.0
    points = set(config.checkpoints) | {config.episodes}
    convergence = None
    try:
        env.action_space.seed(seed)
        for episode in trange(1, config.episodes + 1, desc=f'{label} seed={seed}'):
            if device.type == 'cuda':
                torch.cuda.synchronize(device)
            start = perf_counter()
            state, _ = env.reset(seed=seed if episode == 1 else None)
            total, length, losses = 0.0, 0, []
            while True:
                action = agent.act(state, epsilon)
                next_state, reward, terminated, truncated, _ = env.step(action)
                agent.buffer.add(Transition(state, action, reward, next_state, terminated, truncated))
                loss = agent.optimize()
                if loss is not None:
                    losses.append(loss)
                steps += 1
                length += 1
                total += reward
                if steps % config.target_update == 0:
                    agent.sync_target()
                state = next_state
                if terminated or truncated:
                    break
            if device.type == 'cuda':
                torch.cuda.synchronize(device)
            elapsed += perf_counter() - start
            rewards.append(total)
            rolling = float(np.mean(rewards[-config.window:]))
            if convergence is None and episode >= config.window and rolling >= config.convergence:
                convergence = episode
            history.append(dict(episode=episode, reward=total, length=length,
                                rolling_reward=rolling, loss=float(np.mean(losses)) if losses else None,
                                updates=len(losses), epsilon=epsilon, env_steps=steps,
                                training_seconds=elapsed))
            # Уменьшение epsilon один раз после каждого эпизода.
            epsilon = max(config.epsilon_min, epsilon * config.epsilon_decay)
            if episode in points:
                checkpoint = directory / f'episode_{episode}.pt'
                torch.save(dict(online=agent.online.state_dict(), architecture=architecture,
                                config=asdict(config), seed=seed, episode=episode), checkpoint)
                write_csv(directory / 'history.csv', history)
                metrics, rows = evaluate(agent, config)
                write_csv(directory / f'eval_{episode}.csv', rows)
                result = dict(experiment=experiment, label=label, architecture=architecture,
                              seed=seed, episode=episode, device=str(device),
                              parameters=agent.online.parameter_count, training_seconds=elapsed,
                              env_steps=steps, convergence_episode=convergence,
                              converged=convergence is not None, checkpoint=checkpoint.name,
                              training_metrics=episode_metrics(rewards, [h['length'] for h in history], config.max_steps),
                              **metrics)
                write_json(directory / f'metrics_{episode}.json', result)
                if episode == config.episodes:
                    write_json(directory / 'metrics.json', result)
            elif episode % 10 == 0:
                write_csv(directory / 'history.csv', history)
    finally:
        env.close()
    return result
```

### `src/core/evaluator.py`

```python
"""Независимая оценка фиксированной стратегии."""
from pathlib import Path
import torch
from src.config import Config
from src.core.environment import make_env
from src.plugins.agents import Agent, DQNAgent, RandomAgent
from src.utils.metrics import episode_metrics


def evaluate(agent: Agent, config: Config, render: bool = False) -> tuple[dict, list[dict]]:
    """Жадная оценка без оптимизации и записи переходов в память."""
    env = make_env(render)
    network = agent.online if isinstance(agent, DQNAgent) else None
    training = network.training if network is not None else False
    if network is not None:
        network.eval()
    rows = []
    try:
        with torch.no_grad():
            for i in range(config.eval_episodes):
                seed = config.eval_seed + i
                state, _ = env.reset(seed=seed)
                env.action_space.seed(seed)
                if isinstance(agent, RandomAgent):
                    agent.rng.seed(seed)
                reward_sum, steps = 0.0, 0
                while True:
                    state, reward, terminated, truncated, _ = env.step(agent.act(state))
                    reward_sum += reward
                    steps += 1
                    if terminated or truncated:
                        break
                rows.append(dict(episode=i + 1, seed=seed, reward=reward_sum, length=steps))
    finally:
        env.close()
        if network is not None:
            network.train(training)
    return episode_metrics([r['reward'] for r in rows], [r['length'] for r in rows], config.max_steps), rows


def load_agent(path: Path, device: torch.device) -> tuple[DQNAgent, Config]:
    """Восстанавливает архитектуру и веса из собственного checkpoint."""
    data = torch.load(path, map_location=device, weights_only=True)
    config = Config(**data['config'])
    agent = DQNAgent(data['architecture'], config, device, data['seed'])
    agent.online.load_state_dict(data['online'])
    agent.sync_target()
    return agent, config
```
