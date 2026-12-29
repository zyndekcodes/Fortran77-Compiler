"""Passagem de argumentos por referência e posição do resultado na pilha da EWVM."""

from .arvore import Scalar


def param_offsets(index: int, count: int) -> tuple[int, int]:
    if not 0 <= index < count:
        raise ValueError(f"Parâmetro {index} fora dos {count} argumentos")

    # Cada referência ocupa duas posições, uma para a base e outra para o deslocamento.
    # Em TROCA(X, Y), X fica em (-4, -3) e Y em (-2, -1) relativamente a FP.
    pos = -2 * (count - index)
    return pos, pos + 1


def result_offset(count: int) -> int:
    if count < 0:
        raise ValueError("Número de argumentos negativo")

    # O resultado fica logo antes do primeiro par.
    return -2 * count - 1


def emit_call(label: str, refs: list[list[str]], returns: Scalar | None) -> list[str]:
    code = []

    # Só as funções precisam de espaço para o resultado.
    if returns == "REAL":
        code.append("PUSHF 0.0")
    elif returns is not None:
        code.append("PUSHI 0")

    # Cada bloco coloca na pilha a base e o deslocamento de um argumento.
    for ref in refs:
        code.extend(ref)

    code.append(f"PUSHA {label}")
    code.append("CALL")

    # o POP tira so os argumentos e deixa o resultado da funcao no topo
    if refs:
        code.append(f"POP {2 * len(refs)}")

    return code
