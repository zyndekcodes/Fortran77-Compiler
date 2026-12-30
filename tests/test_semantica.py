"""Testes da análise semântica."""

import unittest

from src.arvore import Decl
from src.erros import CompileError
from src.semantica import analyze
from tests.anotadas import checked
from tests.arvores import raw
from tests.comparar import iguais


class TestSemantica(unittest.TestCase):
    def test_exemplos(self):
        for caso in ("soma",):
            with self.subTest(caso=caso):
                self.assertTrue(iguais(analyze(raw(caso)), checked(caso)))
    """Testes da análise semântica."""

import unittest

from src.arvore import Const, Decl, Name, Print
from src.erros import CompileError
from src.semantica import analyze
from tests.anotadas import checked
from tests.arvores import raw
from tests.comparar import iguais


class TestSemantica(unittest.TestCase):
    def test_exemplos(self):
        for caso in ("soma",):
            with self.subTest(caso=caso):
                self.assertTrue(iguais(analyze(raw(caso)), checked(caso)))

    def test_nome_nao_declarado(self):
        with self.assertRaises(CompileError) as contexto:
            analyze(raw("erro_nome"))

        erro = contexto.exception
        self.assertEqual(erro.phase, "semantic")
        self.assertEqual(erro.line, 3)
        self.assertIn("Y", erro.message)

    def test_nome_nao_declarado_no_print(self):
        prog = raw("soma")
        prog.main.body.append(Print([Name("Z", line=5)], line=5))

        with self.assertRaises(CompileError) as contexto:
            analyze(prog)

        erro = contexto.exception
        self.assertEqual(erro.line, 5)
        self.assertIn("Z", erro.message)

    def test_variavel_repetida(self):
        prog = raw("soma")
        prog.main.declarations.append(Decl("X", "REAL", line=3))

        with self.assertRaises(CompileError) as contexto:
            analyze(prog)

        erro = contexto.exception
        self.assertEqual(erro.phase, "semantic")
        self.assertEqual(erro.line, 3)
        self.assertIn("X", erro.message)

    def test_tipos_das_constantes(self):
        constantes = [Const(v, line=5) for v in (2, 2.5, True, "ola")]
        prog = raw("soma")
        prog.main.body.append(Print(constantes, line=5))

        analyze(prog)

        tipos = [c.dtype for c in constantes]
        self.assertEqual(tipos, ["INTEGER", "REAL", "LOGICAL", "STRING"])
