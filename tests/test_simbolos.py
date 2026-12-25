import unittest

from src.arvore import Apply, Cast, Expr
from tests import VALIDOS
from tests.anotadas import checked
from tests.arvores import raw
from tests.comparar import iguais, nos


class TestSimbolos(unittest.TestCase):
    def test_todas_as_expressoes_tem_tipo(self):
        for caso in VALIDOS:
            with self.subTest(caso=caso):
                res = checked(caso)
                prog = res.program
                unidades = [prog.main] + prog.subprograms

                self.assertEqual(set(res.scopes), {u.name for u in unidades})

                for node in nos(prog):
                    if isinstance(node, Expr):
                        self.assertIn(node.dtype, ("INTEGER", "REAL", "LOGICAL", "STRING"))

                    if isinstance(node, Apply):
                        self.assertIn(node.kind, ("ARRAY", "FUNCTION", "INTRINSIC"))

    def test_array_ou_funcao(self):
        arr = checked("array")
        fn = checked("dobro")

        self.assertEqual(arr.program.main.body[0].target.kind, "ARRAY")
        self.assertEqual(fn.program.main.body[1].items[0].kind, "FUNCTION")
        self.assertNotIn("DOBRO", fn.scopes["EXEMPLO"].symbols)
        self.assertEqual(fn.scopes["DOBRO"].symbols["DOBRO"].role, "RESULT")

    def test_continue_do_ciclo(self):
        res = checked("ciclo")
        loop = res.program.main.body[1]

        self.assertEqual(loop.end_label, loop.end.label)
        self.assertEqual(res.scopes["SOMA3"].labels[10], loop.end.line)

    def test_cast_da_divisao(self):
        div = checked("misto").program.main.body[0].value

        self.assertIsInstance(div.left, Cast)
        self.assertEqual(div.left.value.dtype, "INTEGER")
        self.assertEqual(div.left.dtype, "REAL")
        self.assertNotIsInstance(raw("misto").main.body[0].value.left, Cast)

    def test_mod_e_goto(self):
        res = checked("par")
        corpo = res.program.main.body

        self.assertEqual(res.scopes["PAR"].symbols["A"].size, 1)
        self.assertEqual(corpo[1].value.left.kind, "INTRINSIC")
        self.assertEqual(corpo[2].then_body[0].destination, corpo[4].label)

    def test_comparacao_estrita(self):
        res = checked("array")
        self.assertTrue(iguais(res, checked("array")))

        res.scopes["EXTREMOS"].symbols["A"].size = 3.0
        self.assertFalse(iguais(res, checked("array")))
        self.assertFalse(iguais({True: 6}, {1: 6}))

    def test_erro_nome_nao_tem_exemplo_anotado(self):
        with self.assertRaises(ValueError):
            checked("erro_nome")
