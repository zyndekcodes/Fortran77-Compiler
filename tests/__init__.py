"""Programas Fortran de referência para os testes do compilador."""

from pathlib import Path


PASTA = Path(__file__).parent / "casos"
VALIDOS = ("soma", "array", "ciclo", "misto", "par", "dobro", "troca")
CASOS = VALIDOS + ("erro_nome",)


def source(caso: str) -> str:
    if caso not in CASOS:
        raise ValueError(f"Caso desconhecido: {caso}")

    ficheiro = PASTA / f"{caso}.f"
    return ficheiro.read_text(encoding="utf-8")
