from src.plugins.base_agent import BaseAgent


class SARSAAgent(BaseAgent):
    """On-policy: TD-цель использует следующее выбранное действие."""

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

        target = reward if terminated else reward + self.params.gamma * self.q[next_s, next_a]
        self.q[s, a] += self.params.alpha * (target - self.q[s, a])
