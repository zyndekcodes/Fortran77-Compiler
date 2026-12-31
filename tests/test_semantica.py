import unittest

from src.arvore import Const, Decl, Name, Print, Apply , Binary
from src.erros import CompileError
from src.semantica import analyze
from tests.anotadas import checked
from tests.arvores import raw
from tests.comparar import iguais


class TestSemantica(unittest.TestCase):
    def test_exemplos(self):
        for caso in ("soma","array"):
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

    def test_indices_errados(self):
        um = Const(1, line=6)
        casos = {
            "abaixo do limite": [Const(0, line=6)],
            "acima do limite": [Const(4, line=6)],
            "real": [Const(2.5, line=6)],
            "dois índices": [um, um],
            "sem índice": [],
        }

        for nome, args in casos.items():
            with self.subTest(caso=nome):
                prog = raw("array")
                prog.main.body.append(Print([Apply("A", args, line=6)], line=6))

                with self.assertRaises(CompileError) as contexto:
                    analyze(prog)

                self.assertEqual(contexto.exception.line, 6)

    def test_indice_variavel(self):
        prog = raw("array")
        prog.main.declarations.append(Decl("I", "INTEGER", line=2))
        acesso = Apply("A", [Name("I", line=6)], line=6)
        prog.main.body.append(Print([acesso], line=6))

        analyze(prog)

        self.assertEqual(acesso.kind, "ARRAY")
        self.assertEqual(acesso.dtype, "INTEGER")

    def test_operadores(self):
        casos = [
            (5, "/", 2, "INTEGER"),
            (5, "/", 2.0, "REAL"),
            (5.0, "*", 2, "REAL"),
            (5, ".GT.", 2, "LOGICAL"),
            (5, ".EQ.", 2.0, "LOGICAL"),
            (True, ".AND.", False, "LOGICAL"),
        ]

        for a, op, b, tipo in casos:
            with self.subTest(conta=f"{a} {op} {b}"):
                conta = Binary(op, Const(a, line=5), Const(b, line=5), line=5)
                prog = raw("soma")
                prog.main.body.append(Print([conta], line=5))

                analyze(prog)

                self.assertEqual(conta.dtype, tipo)
                self.assertEqual(conta.left.dtype, conta.right.dtype)

    def test_operadores_com_tipos_errados(self):
        casos = [("ola", "+", 1), (True, ".LT.", 1), (True, ".OR.", 1), (5, ".AND.", 2)]

        for a, op, b in casos:
            with self.subTest(conta=f"{a} {op} {b}"):
                conta = Binary(op, Const(a, line=5), Const(b, line=5), line=5)
                prog = raw("soma")
                prog.main.body.append(Print([conta], line=5))

                with self.assertRaises(CompileError) as contexto:
                    analyze(prog)

                self.assertEqual(contexto.exception.line, 5)