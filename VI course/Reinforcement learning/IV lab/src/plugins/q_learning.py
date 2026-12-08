from src.plugins.base_agent import BaseAgent


class QLearningAgent(BaseAgent):
    """Off-policy: TD-цель использует максимум по действиям"""

    def update(
        self,
        s: int,
        a: int,
        reward: float,
        next_s: int,
        terminated: bool,
        next_a: int = 0
    ) -> None:
        """Выполняет TD-обновление"""

        # После естественного завершения будущей награды нет
        target = reward if terminated else reward + self.params.gamma * self.q[next_s].max()
        self.q[s, a] += self.params.alpha * (target - self.q[s, a])
