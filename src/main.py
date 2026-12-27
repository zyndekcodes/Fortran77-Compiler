"""Ler o .f, passar pelas etapas do compilador e guardar o .vm."""

import argparse
import sys
from copy import deepcopy
from pathlib import Path
from pprint import pprint

from .erros import CompileError, etapa_em_falta


def argumentos(argv):
    cli = argparse.ArgumentParser(description="Compilador de Fortran 77 para EWVM")

    cli.add_argument("programa", type=Path, help="ficheiro Fortran")
    cli.add_argument("-o", type=Path, dest="saida", help="onde guardar o .vm")
    cli.add_argument("--ir", action="store_true", help="mostrar a árvore anotada")
    cli.add_argument("-O", action="store_true", dest="otimizar", help="otimizar o código")

    return cli.parse_args(argv)


def carregar_etapas(otimizar):
    # Assim o --help já funciona enquanto cada um escreve a sua parte.
    from .parser import parse
    from .semantica import analyze
    from .gerador import generate

    if otimizar:
        from .otimizador import optimize
    else:
        optimize = None

    return parse, analyze, optimize, generate


def compilar(texto, args):
    parse, analyze, optimize, generate = carregar_etapas(args.otimizar)

    arvore = parse(texto)
    res = analyze(arvore)

    if args.otimizar:
        # O otimizador pode mexer na árvore sem estragar o resultado da semântica.
        res = optimize(deepcopy(res))

    if args.ir:
        pprint(res, sort_dicts=False)

    return generate(res)


def mostrar_erro(ficheiro, texto, erro):
    print(f"{ficheiro} | {erro}", file=sys.stderr)
    linhas = texto.splitlines()

    if 1 <= erro.line <= len(linhas):
        print(f"    {linhas[erro.line - 1]}", file=sys.stderr)


def main(argv=None) -> int:
    args = argumentos(argv)
    entrada = args.programa

    try:
        texto = entrada.read_text(encoding="utf-8")
        saida = args.saida or entrada.with_suffix(".vm")

        if saida.exists() and saida.samefile(entrada):
            print("A saída não pode substituir o ficheiro de entrada.", file=sys.stderr)
            return 1

        code = compilar(texto, args)

        if not isinstance(code, str) or not code.strip():
            print("O gerador não devolveu código EWVM.", file=sys.stderr)
            return 1

        # Só abrimos o ficheiro de saída se a compilação tiver corrido bem.
        saida.write_text(code, encoding="utf-8")
        return 0

    except CompileError as erro:
        mostrar_erro(entrada, texto, erro)

    except ModuleNotFoundError as erro:
        print(etapa_em_falta(erro), file=sys.stderr)

    except (OSError, UnicodeError, NotImplementedError) as erro:
        print(erro, file=sys.stderr)

    return 1
