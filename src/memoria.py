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
    total: int                        # células a reservar para as variáveis desta unidade


def mapa_memoria(unidade: Unit, res: CheckedProgram) -> Memoria:
    scope = res.scopes[unidade.name]
    funcoes = {sub.name for sub in res.program.subprograms if sub.kind == "FUNCTION"}

    base = "GP" if unidade.kind == "PROGRAM" else "FP"
    pos = {}
    refs = {}

    # Os argumentos e o eventual resultado já estão na pilha à entrada do subprograma.
    n = len(unidade.params)

    for i, nome in enumerate(unidade.params):
        refs[nome] = param_offsets(i, n)

    if unidade.kind == "FUNCTION":
        pos[unidade.name] = result_offset(n)

    # conta a ordem das declaracoes no Fortran, nao a da tabela de simbolos
    # INTEGER A(3), X reserva as posições 0 a 2 para A e a posição 3 para X.
    total = 0

    for decl in unidade.declarations:
        nome = decl.name
        simbolo = scope.symbols.get(nome)

        # No programa principal, a declaração de uma função só indica o tipo do resultado.
        if simbolo is None:
            if nome in funcoes:
                continue

            raise CompileError("codegen", decl.line, f"Falta o símbolo {nome} em {unidade.name}")

        if simbolo.role != "VARIABLE":
            continue

        pos[nome] = total
        total += 1 if simbolo.size is None else simbolo.size

    return Memoria(base, pos, refs, total)
