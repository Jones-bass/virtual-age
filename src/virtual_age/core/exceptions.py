"""Exceções específicas da biblioteca."""


class VirtualAgeError(Exception):
    """Erro base da biblioteca."""


class ConfigurationError(VirtualAgeError):
    """Configuração obrigatória ausente ou inválida."""


class APIError(VirtualAgeError):
    """Erro HTTP ou de comunicação com a API."""

    def __init__(self, message: str, *, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class ResponseFormatError(APIError):
    """A API retornou conteúdo que não pôde ser interpretado como JSON."""
