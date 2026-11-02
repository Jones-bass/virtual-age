"""Logging sem registrar tokens ou cabeçalhos de autenticação."""
import logging


def get_logger(name: str = "virtual_age") -> logging.Logger:
    return logging.getLogger(name)
