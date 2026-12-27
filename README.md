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

Já temos os exemplos de Fortran e as respetivas árvores, o mapa de memória, as chamadas à VM e a linha de comandos. O lexer, o parser, a semântica, a otimização e a geração de código ficam para as branches de cada elemento. A compilação completa ainda não está disponível.

```bash
python -m tests.testar ver soma
python fortran_compiler.py --help
```

O primeiro comando mostra o Fortran, a árvore do parser e a árvore anotada. Por exemplo, em `misto` dá para ver o `Cast` que converte 5 para real antes da divisão.

## Trabalhar em paralelo

Ler as [convenções](doc/doc.md) antes de alterar as classes ou as assinaturas públicas. Criar os módulos quando se começar a implementar cada etapa. Os comandos abaixo testam a etapa indicada assim que ela estiver disponível.

| Quem | Módulos a implementar em `src/` | Dados para começar | Comando |
|---|---|---|---|
| zyndek | `lexer.py`, `parser.py` | [Programas Fortran](tests/casos) | `python -m tests.testar parser soma` |
| Cheesy | `semantica.py` | [Árvores sem tipos](tests/arvores.py) | `python -m tests.testar semantica misto` |
| Jet | `gerador.py`, `otimizador.py` | [Árvores anotadas](tests/anotadas.py) | `python -m tests.testar vm array` |

- Para testar o diagnóstico de uma variável em falta, usar `python -m tests.testar semantica erro_nome`.
- Para testar a otimização, usar `python -m tests.testar vm soma -O`. O código sai em `stdout` e os valores esperados em `stderr`. Comparar o resultado na [EWVM](https://ewvm.epl.di.uminho.pt/) com os [exemplos](tests/ewvm.py).
- Os testes da linha de comandos simulam as etapas em falta. Cada pessoa acrescenta testes para o seu módulo, num ficheiro `tests/test_*.py`.

## Quando as etapas estiverem integradas

```bash
python fortran_compiler.py tests/casos/soma.f
python fortran_compiler.py --ir -O -o soma-opt.vm tests/casos/soma.f
```

O primeiro comando escreve `tests/casos/soma.vm`. O segundo mostra a árvore otimizada e escreve `soma-opt.vm`. Ambos os programas devem imprimir 5 na EWVM. Para a entrega, juntar os ficheiros `.vm` gerados e os resultados observados aos testes.
