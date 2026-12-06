"""Доменные исключения."""
class ChartStatisticsError(Exception):
    """Базовая ошибка обработки."""
class PresentationError(ChartStatisticsError):
    """Ошибка чтения презентации."""
