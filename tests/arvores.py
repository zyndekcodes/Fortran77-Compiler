"""AST esperada para cada .f, construída à mão. Ainda não há tipos nas expressões."""

from src.arvore import (
    Apply, Assign, Binary, Call, Const, Continue, Decl, Do, Goto, If,
    Name, Print, Program, Read, Return, Unit,
)


def soma():
    decls = [Decl("X", "INTEGER", line=2)]

    conta = Binary("+", Const(2, line=3), Const(3, line=3), line=3)
    corpo = [
        Assign(Name("X", line=3), conta, line=3),
        Print([Name("X", line=4)], line=4),
    ]

    return Program(Unit("SOMA", decls, corpo, line=1))


def elem(i, linha):
    # A(i) aparece várias vezes em array.f e par.f.
    indice = Const(i, line=linha)
    return Apply("A", [indice], line=linha)


def array():
    decls = [Decl("A", "INTEGER", size=3, line=2)]

    soma = Binary("+", elem(1, 5), elem(3, 5), line=5)
    corpo = [
        Assign(elem(1, 3), Const(4, line=3), line=3),
        Assign(elem(3, 4), Const(9, line=4), line=4),
        Print([soma], line=5),
    ]

    return Program(Unit("EXTREMOS", decls, corpo, line=1))


def ciclo():
    decls = [Decl("I", "INTEGER", line=2), Decl("S", "INTEGER", line=2)]

    soma = Binary("+", Name("S", line=5), Name("I", line=5), line=5)
    loop = Do(
        end_label=10,
        variable=Name("I", line=4),
        start=Const(1, line=4),
        limit=Const(3, line=4),
        body=[Assign(Name("S", line=5), soma, line=5)],
        end=Continue(label=10, line=6),
        line=4,
    )

    corpo = [
        Assign(Name("S", line=3), Const(0, line=3), line=3),
        loop,
        Print([Name("S", line=7)], line=7),
    ]

    return Program(Unit("SOMA3", decls, corpo, line=1))


def misto():
    decls = [Decl("R", "REAL", line=2)]

    div = Binary("/", Const(5, line=3), Const(2.0, line=3), line=3)
    corpo = [
        Assign(Name("R", line=3), div, line=3),
        Print([Name("R", line=4)], line=4),
    ]

    return Program(Unit("METADE", decls, corpo, line=1))


def par():
    decls = [Decl("A", "INTEGER", size=1, line=2), Decl("OK", "LOGICAL", line=3)]

    resto = Apply("MOD", [elem(1, 5), Const(2, line=5)], line=5)
    eh_par = Binary(".EQ.", resto, Const(0, line=5), line=5)

    corpo = [
        Read([elem(1, 4)], line=4),
        Assign(Name("OK", line=5), eh_par, line=5),
        If(Name("OK", line=6), [Goto(20, line=6)], line=6),
        Print([Const("Impar!", line=7)], line=7),
        Print([Const("x=", line=8), elem(1, 8)], label=20, line=8),
    ]

    return Program(Unit("PAR", decls, corpo, line=1))


def dobro():
    decls = [Decl("X", "INTEGER", line=2), Decl("DOBRO", "INTEGER", line=2)]
    chamada = Apply("DOBRO", [Name("X", line=4)], line=4)

    corpo = [
        Assign(Name("X", line=3), Const(9, line=3), line=3),
        Print([chamada], line=4),
    ]
    main = Unit("EXEMPLO", decls, corpo, line=1)

    # A função vem a seguir ao END do programa principal.
    produto = Binary("*", Name("N", line=8), Const(2, line=8), line=8)
    func = Unit(
        name="DOBRO",
        declarations=[Decl("N", "INTEGER", line=7)],
        body=[Assign(Name("DOBRO", line=8), produto, line=8), Return(line=9)],
        kind="FUNCTION",
        params=["N"],
        returns="INTEGER",
        line=6,
    )

    return Program(main, [func])


def troca():
    decls = [Decl("A", "INTEGER", line=2), Decl("B", "INTEGER", line=2)]
    args = [Name("A", line=5), Name("B", line=5)]

    corpo = [
        Assign(Name("A", line=3), Const(4, line=3), line=3),
        Assign(Name("B", line=4), Const(9, line=4), line=4),
        Call("TROCA", args, line=5),
        Print([Name("A", line=6)], line=6),
        Print([Name("B", line=7)], line=7),
    ]
    main = Unit("TESTE", decls, corpo, line=1)

    locais = [Decl(nome, "INTEGER", line=10) for nome in ("X", "Y", "AUX")]
    passos = [
        Assign(Name("AUX", line=11), Name("X", line=11), line=11),
        Assign(Name("X", line=12), Name("Y", line=12), line=12),
        Assign(Name("Y", line=13), Name("AUX", line=13), line=13),
        Return(line=14),
    ]
    sub = Unit("TROCA", locais, passos, kind="SUBROUTINE", params=["X", "Y"], line=9)

    return Program(main, [sub])


def erro_nome():
    decls = [Decl("X", "INTEGER", line=2)]
    corpo = [Assign(Name("X", line=3), Name("Y", line=3), line=3)]

    return Program(Unit("ERRO", decls, corpo, line=1))


def raw(caso: str) -> Program:
    # Guardamos as funções para criar uma árvore nova em cada teste.
    criar = {
        "soma": soma,
        "array": array,
        "ciclo": ciclo,
        "misto": misto,
        "par": par,
        "dobro": dobro,
        "troca": troca,
        "erro_nome": erro_nome,
    }

    return criar[caso]()
