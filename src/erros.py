from typing import Literal

Phase = Literal["lexical", "syntax", "semantic", "codegen"]


class CompileError(Exception):
    """A etapa diz o que falhou. O main junta o ficheiro e a linha de código."""

    def __init__(self, phase: Phase, line: int, message: str):
        self.phase = phase
        self.line = line
        self.message = message

        super().__init__(f"{phase} | linha {line} | {message}")


def etapa_em_falta(erro: ModuleNotFoundError) -> str:
    # Se faltar uma dependência dentro de uma etapa, queremos ver o erro original.
    etapas = ("src.lexer", "src.parser", "src.semantica", "src.otimizador", "src.gerador")

    if erro.name not in etapas:
        raise erro

    ficheiro = erro.name.replace(".", "/") + ".py"
    return f"Ainda falta implementar {ficheiro}."
