"""Posições das variáveis de uma unidade na EWVM."""

from dataclasses import dataclass

from .arvore import Unit
from .chamadas import param_offsets, result_offset
from .erros import CompileError
from .simbolos import CheckedProgram


@dataclass
class Memoria:
    base: str                         # GP no programa principal, FP nos subprogramas
    pos: dict[str, int]               # variável -> posição inicial
    refs: dict[str, tuple[int, int]]  # parâmetro -> posições da base e do offset
    total: int                        # células que ainda temos de reservar


def mapa_memoria(unidade: Unit, res: CheckedProgram) -> Memoria:
    scope = res.scopes[unidade.name]
    funcoes = {sub.name for sub in res.program.subprograms if sub.kind == "FUNCTION"}

    base = "GP" if unidade.kind == "PROGRAM" else "FP"
    pos = {}
    refs = {}

    # O código de quem chamou a função já pôs isto na pilha.
    n = len(unidade.params)

    for i, nome in enumerate(unidade.params):
        refs[nome] = param_offsets(i, n)

    if unidade.kind == "FUNCTION":
        pos[unidade.name] = result_offset(n)

    # Reservar pela ordem em que as variáveis aparecem no Fortran.
    # INTEGER A(3), X fica com A nas posições 0..2 e X na 3.
    total = 0

    for decl in unidade.declarations:
        nome = decl.name
        simbolo = scope.symbols.get(nome)

        # A declaração de uma função no main só indica o tipo do resultado.
        if simbolo is None:
            if nome in funcoes:
                continue

            raise CompileError("codegen", decl.line, f"Falta o símbolo {nome} em {unidade.name}")

        if simbolo.role != "VARIABLE":
            continue

        pos[nome] = total
        total += 1 if simbolo.size is None else simbolo.size

    return Memoria(base, pos, refs, total)
