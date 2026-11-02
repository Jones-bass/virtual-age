"""Cliente HTTP reutilizável. Não remodela o JSON retornado pela API."""

from typing import Any, Mapping
import requests
from requests import Session

from virtual_age.core.config import Settings
from virtual_age.core.exceptions import APIError, ResponseFormatError


class VirtualAgeClient:
    def __init__(self, settings: Settings | None = None, *, session: Session | None = None):
        self.settings = settings or Settings.from_env()
        self.session = session or requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.settings.token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        })

    def request(
        self,
        method: str,
        endpoint: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> Any:
        url = endpoint if endpoint.startswith(("http://", "https://")) else (
            f"{self.settings.base_url}/{endpoint.lstrip('/')}"
        )
        try:
            response = self.session.request(
                method=method.upper(), url=url, params=params, json=json, data=data,
                headers=headers, timeout=timeout or self.settings.timeout,
            )
            response.raise_for_status()
        except requests.Timeout as exc:
            raise APIError(f"Tempo limite excedido ao consultar {url}.") from exc
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            body = exc.response.text[:1000] if exc.response is not None else ""
            raise APIError(f"Erro HTTP ao consultar {url}: {status}. Resposta: {body}", status_code=status) from exc
        except requests.RequestException as exc:
            raise APIError(f"Falha de comunicação ao consultar {url}: {exc}") from exc
        try:
            return response.json()
        except ValueError as exc:
            raise ResponseFormatError(
                f"A resposta de {url} não contém JSON válido.", status_code=response.status_code
            ) from exc

    def get(self, endpoint: str, **kwargs: Any) -> Any:
        return self.request("GET", endpoint, **kwargs)

    def post(self, endpoint: str, **kwargs: Any) -> Any:
        return self.request("POST", endpoint, **kwargs)

    def close(self) -> None:
        self.session.close()

    def __enter__(self) -> "VirtualAgeClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
