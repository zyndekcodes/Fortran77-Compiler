"""Correr só uma etapa com os dados de exemplo."""

import argparse
import re
import sys
from pprint import pprint

from src.erros import CompileError, etapa_em_falta
from tests import CASOS, source
from tests.anotadas import checked
from tests.arvores import raw
from tests.comparar import iguais
from tests.ewvm import EXEMPLOS


def mostrar_io(caso):
    # Se redirecionarmos a saída para um .vm, só queremos lá o código.
    for entrada, saida in EXEMPLOS[caso]:
        print(f"Entrada {entrada!r} -> saída esperada {saida!r}", file=sys.stderr)


def ver(caso):
    print(source(caso))
    pprint(raw(caso), sort_dicts=False)

    if caso in EXEMPLOS:
        pprint(checked(caso), sort_dicts=False)
        mostrar_io(caso)


def comparar(res, esperado):
    if iguais(res, esperado):
        print("OK")
        return

    print("Esperado")
    pprint(esperado)
    print("Obtido")
    pprint(res)
    raise ValueError("As árvores são diferentes")


def verificar_semantica(caso, analyze):
    if caso != "erro_nome":
        comparar(analyze(raw(caso)), checked(caso))
        return

    # 'Y' tem de aparecer como nome. Um 'y' no meio de 'type' não conta.
    try:
        analyze(raw(caso))
    except CompileError as erro:
        tem_y = re.search(r"\bY\b", erro.message, re.IGNORECASE)

        if erro.phase != "semantic" or erro.line != 3 or not tem_y:
            raise

        print("OK", erro)
        return

    raise ValueError("Faltou assinalar o Y não declarado na linha 3")


def gerar_vm(caso, otimizar):
    if caso not in EXEMPLOS:
        raise ValueError("A semântica deve rejeitar este caso antes da geração")

    from src.gerador import generate

    res = checked(caso)

    if otimizar:
        from src.otimizador import optimize
        res = optimize(res)

    code = generate(res)

    if not isinstance(code, str) or not code.strip():
        raise ValueError("O gerador não devolveu código EWVM")

    print(code, end="" if code.endswith("\n") else "\n")
    mostrar_io(caso)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("etapa", choices=["ver", "parser", "semantica", "vm"])
    cli.add_argument("caso", choices=CASOS)
    cli.add_argument("-O", action="store_true", dest="otimizar")
    args = cli.parse_args()
    caso = args.caso

    if args.otimizar and args.etapa != "vm":
        cli.error("-O só se usa com a etapa vm")

    try:
        if args.etapa == "ver":
            ver(caso)

        elif args.etapa == "parser":
            from src.parser import parse
            comparar(parse(source(caso)), raw(caso))

        elif args.etapa == "semantica":
            from src.semantica import analyze
            verificar_semantica(caso, analyze)

        else:
            gerar_vm(caso, args.otimizar)

    except ModuleNotFoundError as erro:
        cli.exit(1, etapa_em_falta(erro) + "\n")

    except (ValueError, CompileError, NotImplementedError) as erro:
        cli.exit(1, f"{erro}\n")


if __name__ == "__main__":
    main()
