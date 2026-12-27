"""Testar a linha de comandos sem precisar do parser, da semântica ou do gerador."""

import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src.erros import CompileError, etapa_em_falta
from src.main import main
from tests import source
from tests.anotadas import checked
from tests.arvores import raw
from tests.testar import verificar_semantica, gerar_vm


class TestCLI(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)

        self.entrada = Path(pasta.name) / "soma.f"
        self.entrada.write_text(source("soma"), encoding="utf-8")
        self.saida = self.entrada.with_suffix(".vm")

        self.res = checked("soma")
        self.passos = []
        self.code = "START\nSTOP\n"

    # Estas quatro funções só servem para verificar quem chama quem.
    def parse(self, texto):
        self.passos.append("parse")
        self.assertEqual(texto, source("soma"))
        return raw("soma")

    def analyze(self, prog):
        self.passos.append("analyze")
        self.assertEqual(prog, raw("soma"))
        return self.res

    def optimize(self, res):
        self.passos.append("optimize")
        res.program.main.name = "OTIMIZADO"
        return res

    def generate(self, res):
        self.passos.append("generate")
        self.nome_gerado = res.program.main.name
        return self.code

    def correr(self, *args):
        self.out = StringIO()
        self.err = StringIO()
        etapas = (self.parse, self.analyze, self.optimize, self.generate)

        # Trocar só o carregamento das etapas. O main e a escrita são os reais.
        with patch("src.main.carregar_etapas", return_value=etapas):
            with redirect_stdout(self.out), redirect_stderr(self.err):
                return main([str(self.entrada), *args])

    def test_normal(self):
        self.assertEqual(self.correr(), 0)
        self.assertEqual(self.passos, ["parse", "analyze", "generate"])
        self.assertEqual(self.saida.read_text(encoding="utf-8"), self.code)
        self.assertEqual(self.out.getvalue(), "")

    def test_opcoes(self):
        outra = self.entrada.parent / "outra.vm"

        self.assertEqual(self.correr("-o", str(outra), "-O", "--ir"), 0)
        self.assertEqual(self.passos, ["parse", "analyze", "optimize", "generate"])
        self.assertEqual(self.res.program.main.name, "SOMA")
        self.assertEqual(self.nome_gerado, "OTIMIZADO")
        self.assertIn("OTIMIZADO", self.out.getvalue())
        self.assertEqual(outra.read_text(encoding="utf-8"), self.code)
        self.assertFalse(self.saida.exists())

    def test_erro_mantem_saida_anterior(self):
        def rejeitar(prog):
            raise CompileError("semantic", 3, "Y não declarado")

        self.entrada.write_text(source("erro_nome"), encoding="utf-8")
        self.saida.write_text("anterior", encoding="utf-8")
        self.parse = lambda texto: raw("erro_nome")
        self.analyze = rejeitar

        self.assertEqual(self.correr(), 1)
        self.assertIn("linha 3", self.err.getvalue())
        self.assertIn("X = Y", self.err.getvalue())
        self.assertNotIn("generate", self.passos)
        self.assertEqual(self.saida.read_text(encoding="utf-8"), "anterior")

    def test_proteger_entrada(self):
        self.assertEqual(self.correr("-o", str(self.entrada)), 1)
        self.assertEqual(self.entrada.read_text(encoding="utf-8"), source("soma"))
        self.assertEqual(self.passos, [])

    def test_gerador_vazio(self):
        self.code = "  \n"
        self.assertEqual(self.correr(), 1)
        self.assertFalse(self.saida.exists())

    def test_pasta_como_entrada(self):
        self.entrada = Path(".")
        self.assertEqual(self.correr(), 1)
        self.assertEqual(self.passos, [])

    def test_etapa_incompleta(self):
        def falta(res):
            raise NotImplementedError("Falta tratar PRINT")

        self.generate = falta
        self.assertEqual(self.correr(), 1)
        self.assertIn("Falta tratar PRINT", self.err.getvalue())
        self.assertFalse(self.saida.exists())

    def test_dependencia_em_falta(self):
        erro = ModuleNotFoundError(name="src.parser")
        self.assertIn("src/parser.py", etapa_em_falta(erro))

        with self.assertRaises(ModuleNotFoundError):
            etapa_em_falta(ModuleNotFoundError(name="ply"))

    def test_diagnostico_errado(self):
        def tipo_errado(prog):
            raise CompileError("semantic", 3, "Type mismatch")

        with self.assertRaises(CompileError):
            verificar_semantica("erro_nome", tipo_errado)

    def test_erro_nome_nao_chega_ao_gerador(self):
        with self.assertRaises(ValueError):
            gerar_vm("erro_nome", False)
