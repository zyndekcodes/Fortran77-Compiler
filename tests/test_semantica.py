import unittest

from src.arvore import Const, Decl, Name, Print, Apply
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

    def test_mod(self):
        def mod(*valores):
            return Apply("MOD", [Const(v, line=5) for v in valores], line=5)

        prog = raw("soma")
        certo = mod(7, 2)
        prog.main.body.append(Print([certo], line=5))
        analyze(prog)
        self.assertEqual((certo.kind, certo.dtype), ("INTRINSIC", "INTEGER"))

        for errado in (mod(7), mod(7, 2, 1), mod(7, 2.0)):
            with self.subTest(args=len(errado.args)):
                prog = raw("soma")
                prog.main.body.append(Print([errado], line=5))

                with self.assertRaises(CompileError) as contexto:
                    analyze(prog)

                self.assertEqual(contexto.exception.line, 5)

    def test_chamada_de_funcao(self):
        # O corpo da função fica vazio porque aqui só interessa a chamada.
        prog = raw("dobro")
        prog.subprograms[0].body = []
        chamada = prog.main.body[1].items[0]

        analyze(prog)
        self.assertEqual((chamada.kind, chamada.dtype), ("FUNCTION", "INTEGER"))

        for nome, args in (("DOBRO", []), ("TRIPLO", [Name("X", line=4)])):
            with self.subTest(nome=nome):
                prog = raw("dobro")
                prog.subprograms[0].body = []
                prog.main.body[1].items = [Apply(nome, args, line=4)]

                with self.assertRaises(CompileError) as contexto:
                    analyze(prog)

                self.assertEqual(contexto.exception.line, 4)