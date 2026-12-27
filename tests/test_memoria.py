import unittest

from src.arvore import Decl
from src.erros import CompileError
from src.memoria import mapa_memoria
from src.simbolos import Symbol
from tests import VALIDOS
from tests.anotadas import checked
from tests.ewvm import EXEMPLOS


class TestMemoria(unittest.TestCase):
    def test_array_antes_de_escalar(self):
        res = checked("array")
        main = res.program.main
        scope = res.scopes[main.name]

        # Acrescentar um escalar para apanhar o erro de reservar só uma célula para A.
        main.declarations.append(Decl("X", "INTEGER", line=2))
        scope.symbols["X"] = Symbol("INTEGER", 2)
        mem = mapa_memoria(main, res)

        self.assertEqual(mem.base, "GP")
        self.assertEqual(mem.pos, {"A": 0, "X": 3})
        self.assertEqual(mem.total, 4)

    def test_ordem_das_declaracoes(self):
        res = checked("ciclo")
        scope = res.scopes["SOMA3"]
        scope.symbols = {"S": scope.symbols["S"], "I": scope.symbols["I"]}

        mem = mapa_memoria(res.program.main, res)
        self.assertEqual(mem.pos, {"I": 0, "S": 1})

    def test_resultado_da_funcao(self):
        res = checked("dobro")
        main = mapa_memoria(res.program.main, res)
        fn = mapa_memoria(res.program.subprograms[0], res)

        self.assertEqual(main.pos, {"X": 0})
        self.assertEqual(fn.pos, {"DOBRO": -3})
        self.assertEqual(fn.refs, {"N": (-2, -1)})
        self.assertEqual(fn.total, 0)

    def test_troca_por_referencia(self):
        res = checked("troca")
        sub = res.program.subprograms[0]
        mem = mapa_memoria(sub, res)

        self.assertEqual(mem.base, "FP")
        self.assertEqual(mem.refs, {"X": (-4, -3), "Y": (-2, -1)})
        self.assertEqual(mem.pos, {"AUX": 0})
        self.assertEqual(mem.total, 1)

    def test_nao_ignorar_variavel_em_falta(self):
        res = checked("soma")
        del res.scopes["SOMA"].symbols["X"]

        with self.assertRaisesRegex(CompileError, "símbolo X"):
            mapa_memoria(res.program.main, res)

    def test_exemplos_para_a_vm(self):
        self.assertEqual(set(EXEMPLOS), set(VALIDOS))
        self.assertEqual(len(EXEMPLOS["par"]), 2)
