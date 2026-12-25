"""Nós da AST. Cada classe guarda os dados de um pedaço do programa."""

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
# O parser ainda não sabe os tipos. A semântica preenche o dtype.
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
    # A(I) tanto pode ser um acesso ao array como uma chamada.
    # Só dá para decidir depois de ver as declarações.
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
    # Em 5 / 2.0 a semântica mete um Cast para REAL à volta do 5.
    value: Expr


# Instruções
# À esquerda do '=' aceitamos X e A(I). Uma chamada a F(I) não serve.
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
    end_label: int  # O label pedido pelo DO.
    variable: Name
    start: Expr
    limit: Expr
    body: list[Stmt]
    end: Continue   # O label que apareceu mesmo no CONTINUE.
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
    # INTEGER X, A(1) dá dois Decl. X tem size=None e A tem size=1.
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
