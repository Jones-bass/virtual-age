"""Configuração centralizada; variáveis do ambiente têm precedência."""

from dataclasses import dataclass
import os
from dotenv import load_dotenv

from virtual_age.core.exceptions import ConfigurationError


@dataclass(frozen=True, slots=True)
class Settings:
    token: str
    timeout: float = 60.0
    base_url: str = "https://apitotvsmoda.bhan.com.br/api/totvsmoda"

    @classmethod
    def from_env(cls, *, dotenv_path: str | None = None) -> "Settings":
        load_dotenv(dotenv_path=dotenv_path, override=False)
        token = os.getenv("TOKEN", "").strip()
        if not token:
            raise ConfigurationError("TOKEN não definido. Configure TOKEN no ambiente ou no .env.")
        try:
            timeout = float(os.getenv("VIRTUAL_AGE_TIMEOUT", "60"))
        except ValueError as exc:
            raise ConfigurationError("VIRTUAL_AGE_TIMEOUT deve ser numérico.") from exc
        if timeout <= 0:
            raise ConfigurationError("VIRTUAL_AGE_TIMEOUT deve ser maior que zero.")
        base_url = os.getenv(
            "VIRTUAL_AGE_BASE_URL",
            "https://apitotvsmoda.bhan.com.br/api/totvsmoda",
        ).rstrip("/")
        return cls(token=token, timeout=timeout, base_url=base_url)
