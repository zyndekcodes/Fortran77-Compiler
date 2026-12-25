# Fortran 77 → EWVM

Projeto de Processamento de Linguagens e Compiladores, 2026/27.

## Ambiente

Usamos Python 3.12, PLY 3.11 e `unittest` da biblioteca padrão. Na raiz do projeto, em Bash, basta criar o ambiente uma vez.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Em PowerShell, usar `py -3.12 -m venv .venv` e `.\.venv\Scripts\Activate.ps1` antes de instalar o PLY.

## Testes

```bash
python -m unittest discover -v
```

A primeira parte do arranque já permite consultar os [casos de Fortran](tests/casos) e as [árvores esperadas](tests/arvores.py).

```bash
python -c 'from tests.arvores import raw; print(raw("soma"))'
```

Consultar as [convenções do grupo](doc/doc.md) antes de alterar uma estrutura comum.
