"""Nós da árvore sintática abstrata de Fortran 77."""

from dataclasses import dataclass, field
from typing import Literal

Scalar = Literal["INTEGER", "REAL", "LOGICAL"]
DataType = Literal["INTEGER", "REAL", "LOGICAL", "STRING"]


# line, dtype e label passam-se pelo nome. Ex. Name("X", line=3).
# Assim os argumentos de cada nó ficam na mesma ordem que no Fortran.
@dataclass(kw_only=True)
class Node:
    line: int


# Expressões
# O tipo das expressões só é preenchido na análise semântica.
@dataclass(kw_only=True)
class Expr(Node):
    dtype: DataType | None = None


@dataclass
class Const(Expr):
    value: int | float | bool | str


@dataclass
class Name(Expr):
    name: str


@dataclass
class Apply(Expr):
    # A(I) pode ser um acesso a um array ou uma chamada.
    # Só dá para distinguir os dois casos com as declarações.
    name: str
    args: list[Expr]
    kind: Literal["ARRAY", "FUNCTION", "INTRINSIC"] | None = None


@dataclass
class Unary(Expr):
    op: str
    operand: Expr


@dataclass
class Binary(Expr):
    op: str
    left: Expr
    right: Expr


@dataclass
class Cast(Expr):
    # Em 5 / 2.0, o Cast converte o 5 para REAL antes da divisão.
    value: Expr


# Instruções
# X e A(I) podem ser destinos de uma atribuição. Uma chamada a F(I) não.
Target = Name | Apply


@dataclass(kw_only=True)
class Stmt(Node):
    label: int | None = None


@dataclass
class Assign(Stmt):
    target: Target
    value: Expr


@dataclass
class Read(Stmt):
    targets: list[Target]


@dataclass
class Print(Stmt):
    items: list[Expr]


@dataclass
class If(Stmt):
    condition: Expr
    then_body: list[Stmt]
    else_body: list[Stmt] = field(default_factory=list)


@dataclass
class Goto(Stmt):
    destination: int


@dataclass
class Continue(Stmt):
    """Para o CONTINUE bastam a linha e o label herdados de Stmt."""


@dataclass
class Do(Stmt):
    end_label: int  # Rótulo indicado no DO.
    variable: Name
    start: Expr
    limit: Expr
    body: list[Stmt]
    end: Continue   # CONTINUE com o rótulo que apareceu no ficheiro.
    step: Expr | None = None


@dataclass
class Call(Stmt):
    name: str
    args: list[Expr]


@dataclass
class Return(Stmt):
    """O RETURN não traz uma expressão. A função atribui o resultado ao seu nome."""


# Declarações e unidades do programa
@dataclass
class Decl(Node):
    # INTEGER X, A(1) cria dois nós Decl. X tem size=None e A tem size=1.
    name: str
    dtype: Scalar
    size: int | None = None


@dataclass
class Unit(Node):
    name: str
    declarations: list[Decl]
    body: list[Stmt]
    kind: Literal["PROGRAM", "FUNCTION", "SUBROUTINE"] = "PROGRAM"
    params: list[str] = field(default_factory=list)  # Pela ordem do cabeçalho.
    returns: Scalar | None = None


@dataclass
class Program:
    main: Unit
    subprograms: list[Unit] = field(default_factory=list)
