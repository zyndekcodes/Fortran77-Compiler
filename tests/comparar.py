"""Comparar os exemplos com as árvores produzidas pelo compilador."""

from dataclasses import fields, is_dataclass

from src.arvore import Node


def nos(obj):
    # Percurso em profundidade. Só entramos nos campos das classes e nas listas.
    if isinstance(obj, Node):
        yield obj

    if is_dataclass(obj):
        for campo in fields(obj):
            filho = getattr(obj, campo.name)
            yield from nos(filho)

    elif isinstance(obj, list):
        for filho in obj:
            yield from nos(filho)


def iguais(a, b) -> bool:
    # Em Python True == 1 == 1.0. No nosso compilador são três tipos diferentes.
    if type(a) is not type(b):
        return False

    if is_dataclass(a):
        for campo in fields(a):
            x = getattr(a, campo.name)
            y = getattr(b, campo.name)

            if not iguais(x, y):
                return False

        return True

    if isinstance(a, list):
        if len(a) != len(b):
            return False

        for x, y in zip(a, b):
            if not iguais(x, y):
                return False

        return True

    if isinstance(a, dict):
        # A mesma armadilha do True e do 1 também se aplica aos labels.
        chaves_a = {(type(k), k) for k in a}
        chaves_b = {(type(k), k) for k in b}

        if chaves_a != chaves_b:
            return False

        for k in a:
            if not iguais(a[k], b[k]):
                return False

        return True

    return a == b
