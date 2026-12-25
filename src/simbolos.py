from dataclasses import dataclass, field
from typing import Literal

from .arvore import Program, Scalar


@dataclass
class Symbol:
    dtype: Scalar
    line: int
    size: int | None = None
    role: Literal["VARIABLE", "PARAMETER", "RESULT"] = "VARIABLE"


@dataclass
class Scope:
    # Cada função tem o seu X, mesmo que o programa principal também tenha um.
    symbols: dict[str, Symbol] = field(default_factory=dict)
    labels: dict[int, int] = field(default_factory=dict)  # label -> linha onde foi definido


@dataclass
class CheckedProgram:
    program: Program
    scopes: dict[str, Scope]

    # O tipo de N em DOBRO(N) está em scopes["DOBRO"].symbols["N"].dtype.
    # A posição na memória só é calculada pelo gerador.
