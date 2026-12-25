"""Testes das árvores que o parser deve construir."""

import unittest

from src.arvore import Cast, Expr
from src.erros import CompileError
from tests import CASOS, source
from tests.arvores import raw
from tests.comparar import iguais, nos


class TestArvores(unittest.TestCase):
    def test_linhas_e_tipos(self):
        for caso in CASOS:
            with self.subTest(caso=caso):
                linhas = source(caso).splitlines()
                self.assertEqual(linhas[-1], "END")

                for node in nos(raw(caso)):
                    self.assertTrue(1 <= node.line <= len(linhas))
                    self.assertNotIsInstance(node, Cast)

                    if isinstance(node, Expr):
                        self.assertIsNone(node.dtype)

    def test_parser_ainda_nao_sabe_se_e_array(self):
        acesso = raw("array").main.body[0].target
        chamada = raw("dobro").main.body[1].items[0]

        self.assertIsNone(acesso.kind)
        self.assertIsNone(chamada.kind)

    def test_cada_arvore_e_nova(self):
        a = raw("soma")
        b = raw("soma")
        self.assertTrue(iguais(a, b))

        a.main.body.clear()
        self.assertEqual(len(b.main.body), 2)
        self.assertFalse(iguais(a, b))

    def test_tipos_dos_literais(self):
        prog = raw("misto")
        prog.main.body[0].value.right.value = 2
        self.assertFalse(iguais(prog, raw("misto")))

        prog = raw("array")
        prog.main.body[0].target.args[0].value = True
        self.assertFalse(iguais(prog, raw("array")))

    def test_linha_do_erro(self):
        y = raw("erro_nome").main.body[0].value
        erro = CompileError("semantic", y.line, "Y não declarado")

        self.assertEqual(erro.line, 3)
        self.assertIn("Y", str(erro))
        self.assertEqual(source("erro_nome").splitlines()[y.line - 1], "X = Y")
