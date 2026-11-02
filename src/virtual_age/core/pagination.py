"""Paginação genérica; cada consulta define seus próprios campos e regras."""

from collections.abc import Callable, Iterator, Mapping
from typing import Any, TypeVar

T = TypeVar("T")


def iterate_pages(
    fetch_page: Callable[[int], Mapping[str, Any]],
    *,
    get_items: Callable[[Mapping[str, Any]], list[T]],
    has_next: Callable[[Mapping[str, Any], int], bool],
    start_page: int = 1,
    max_pages: int = 10_000,
) -> Iterator[T]:
    page = start_page
    for _ in range(max_pages):
        payload = fetch_page(page)
        yield from get_items(payload)
        if not has_next(payload, page):
            return
        page += 1
    raise RuntimeError(f"Paginação excedeu o limite de segurança ({max_pages} páginas).")
