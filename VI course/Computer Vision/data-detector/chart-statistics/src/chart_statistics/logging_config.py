"""Настройка журналирования."""
import logging

def configure_logging(verbose: bool = False) -> None:
    """Настроить единый формат сообщений приложения."""
    logging.basicConfig(level=logging.DEBUG if verbose else logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
