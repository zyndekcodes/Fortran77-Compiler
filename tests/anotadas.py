"""Árvores anotadas e tabelas de símbolos esperadas após a análise semântica."""

from src.arvore import Cast
from src.simbolos import CheckedProgram, Scope, Symbol
from tests import VALIDOS
from tests.arvores import raw


def marcar(tipo, *exprs):
    for expr in exprs:
        expr.dtype = tipo


def acesso_a(elem):
    # Nos dois exemplos com arrays, A e o índice são inteiros.
    elem.kind = "ARRAY"
    marcar("INTEGER", elem, elem.args[0])


def checked(caso: str) -> CheckedProgram:
    if caso not in VALIDOS:
        raise ValueError(f"O caso {caso} não tem uma árvore validada")

    prog = raw(caso)
    corpo = prog.main.body
    tabela = {}

    # As anotações são feitas à mão para que o resultado esperado
    # seja independente da implementação de analyze.
    if caso == "soma":
        tabela["SOMA"] = Scope({"X": Symbol("INTEGER", 2)})

        atrib, print_x = corpo
        soma = atrib.value

        marcar("INTEGER", atrib.target, soma, soma.left, soma.right, print_x.items[0])

    elif caso == "array":
        tabela["EXTREMOS"] = Scope({"A": Symbol("INTEGER", 2, size=3)})

        primeiro, ultimo, print_soma = corpo
        soma = print_soma.items[0]

        for elem in (primeiro.target, ultimo.target, soma.left, soma.right):
            acesso_a(elem)

        marcar("INTEGER", primeiro.value, ultimo.value, soma)

    elif caso == "ciclo":
        vars_loop = {"I": Symbol("INTEGER", 2), "S": Symbol("INTEGER", 2)}
        tabela["SOMA3"] = Scope(vars_loop, labels={10: 6})

        init, loop, print_s = corpo
        passo = loop.body[0]
        soma = passo.value

        marcar("INTEGER", init.target, init.value, loop.variable, loop.start, loop.limit)
        marcar("INTEGER", passo.target, soma, soma.left, soma.right, print_s.items[0])

    elif caso == "misto":
        tabela["METADE"] = Scope({"R": Symbol("REAL", 2)})

        atrib, print_r = corpo
        div = atrib.value

        # O literal 5 continua inteiro. O resultado do Cast é que é real.
        div.left.dtype = "INTEGER"
        div.left = Cast(div.left, line=3, dtype="REAL")

        marcar("REAL", atrib.target, div, div.right, print_r.items[0])

    elif caso == "par":
        tabela["PAR"] = Scope(
            symbols={"A": Symbol("INTEGER", 2, size=1), "OK": Symbol("LOGICAL", 3)},
            labels={20: 8},
        )

        ler, atrib, cond, impar, print_x = corpo
        eq = atrib.value
        resto = eq.left
        resto.kind = "INTRINSIC"

        for elem in (ler.targets[0], resto.args[0], print_x.items[1]):
            acesso_a(elem)

        marcar("INTEGER", resto, resto.args[1], eq.right)
        marcar("LOGICAL", eq, atrib.target, cond.condition)
        marcar("STRING", impar.items[0], print_x.items[0])

    elif caso == "dobro":
        tabela["EXEMPLO"] = Scope({"X": Symbol("INTEGER", 2)})
        tabela["DOBRO"] = Scope({
            "N": Symbol("INTEGER", 7, role="PARAMETER"),
            "DOBRO": Symbol("INTEGER", 6, role="RESULT"),
        })

        atrib, print_val = corpo
        chamada = print_val.items[0]
        chamada.kind = "FUNCTION"
        marcar("INTEGER", atrib.target, atrib.value, chamada, chamada.args[0])

        res = prog.subprograms[0].body[0]
        produto = res.value
        marcar("INTEGER", res.target, produto, produto.left, produto.right)

    elif caso == "troca":
        tabela["TESTE"] = Scope({"A": Symbol("INTEGER", 2), "B": Symbol("INTEGER", 2)})
        tabela["TROCA"] = Scope({
            "X": Symbol("INTEGER", 10, role="PARAMETER"),
            "Y": Symbol("INTEGER", 10, role="PARAMETER"),
            "AUX": Symbol("INTEGER", 10),
        })

        a, b, chamada, print_a, print_b = corpo
        marcar("INTEGER", a.target, a.value, b.target, b.value)
        marcar("INTEGER", *chamada.args, print_a.items[0], print_b.items[0])

        # Na sub-rotina só o RETURN não é uma atribuição.
        for atrib in prog.subprograms[0].body[:-1]:
            marcar("INTEGER", atrib.target, atrib.value)

    return CheckedProgram(prog, tabela)
