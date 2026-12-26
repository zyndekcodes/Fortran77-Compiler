import unittest

from src.chamadas import emit_call, param_offsets, result_offset


class TestChamadas(unittest.TestCase):
    def test_dobro(self):
        x = ["PUSHGP", "PUSHI 0"]
        code = emit_call("dobro", [x], "INTEGER")
        esperado = ["PUSHI 0", "PUSHGP", "PUSHI 0", "PUSHA dobro", "CALL", "POP 2"]

        self.assertEqual(code, esperado)
        self.assertEqual(param_offsets(0, 1), (-2, -1))
        self.assertEqual(result_offset(1), -3)

    def test_troca(self):
        x = ["PUSHGP", "PUSHI 0"]
        y = ["PUSHGP", "PUSHI 1"]
        code = emit_call("troca", [x, y], None)

        self.assertEqual(code, x + y + ["PUSHA troca", "CALL", "POP 4"])
        self.assertEqual(param_offsets(0, 2), (-4, -3))
        self.assertEqual(param_offsets(1, 2), (-2, -1))

    def test_sem_argumentos(self):
        self.assertEqual(emit_call("f", [], "REAL"), ["PUSHF 0.0", "PUSHA f", "CALL"])
        self.assertEqual(emit_call("sub", [], None), ["PUSHA sub", "CALL"])
        self.assertEqual(result_offset(0), -1)

    def test_offsets_invalidos(self):
        for i, n in [(-1, 1), (0, 0), (1, 1)]:
            with self.assertRaises(ValueError):
                param_offsets(i, n)

        with self.assertRaises(ValueError):
            result_offset(-1)
