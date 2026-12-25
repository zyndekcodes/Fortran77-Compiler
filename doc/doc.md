# Convenções do compilador

Estas são as decisões do grupo. Ao mudar um campo ou uma assinatura pública, combinar com quem usa os dados e atualizar o exemplo correspondente.

## 1. Percurso de um programa

Os ficheiros da tabela indicam onde implementar cada etapa. Criamos cada módulo quando começarmos a escrever o respetivo código.

| Ficheiro | Função | Responsabilidade |
|---|---|---|
| `lexer.py` | `lexer()` | Criar um lexer PLY novo, com contagem de linhas a partir de 1. |
| `parser.py` | `parse(source: str) -> Program` | Consumir os tokens com `ply.yacc` e construir a árvore de todo o ficheiro. |
| `semantica.py` | `analyze(program: Program) -> CheckedProgram` | Validar nomes, labels e tipos. Pode anotar a árvore recebida. |
| `otimizador.py` | `optimize(checked: CheckedProgram) -> CheckedProgram` | Transformar a árvore anotada sem alterar o comportamento. |
| `gerador.py` | `generate(checked: CheckedProgram) -> str` | Atribuir endereços e emitir um programa EWVM completo em texto. |
| `main.py` | `main() -> int` | Ler a entrada, ligar as etapas, mostrar erros e escrever a saída. |

O comando `python fortran_compiler.py programa.f` chama `src.main.main`. Só a CLI abre ficheiros da compilação. Sem `-O`, a árvore validada segue diretamente para o gerador. Com `-O`, o otimizador recebe uma cópia. `--ir` apresenta a versão selecionada. Sem `-o`, o nome de saída resulta de substituir a extensão da entrada por `.vm`. Usar UTF-8. Não partilhar estado entre compilações nem importar `tests` no código de produção.

### Exemplo para seguir à mão

Em `soma.f`, o parser lê `x = 2 + 3` na linha 3. Constrói um `Assign` com um `Name("X", line=3)` à esquerda e um `Binary` com os dois inteiros à direita. A semântica procura `X` em `scopes["SOMA"].symbols` e preenche os tipos. O gerador usa `GP[0]` para guardar o resultado. O `PRINT` seguinte escreve 5.

Uma `dataclass` faz aqui o papel de uma `struct` com construtor. Os campos herdados `line`, `label` e `dtype` das expressões ou instruções passam-se pelo nome. `default_factory=list` dá uma lista nova a cada nó. Se dois blocos partilhassem a mesma lista, alterar um também alterava o outro.

## 2. Texto e árvore · zyndek

- Formato livre, uma instrução por linha. Aceitar LF, CRLF e a última linha sem quebra final. Ignorar espaços, tabulações e linhas vazias. Manter a numeração original.
- Ler nomes completos antes de classificar palavras reservadas. Normalizar nomes e operadores para maiúsculas sem mudar literais de texto. `!` inicia um comentário fora de aspas. Admitir também `C` ou `c` isolado no início lógico da linha como comentário, exceto quando seguido por `=` ou `(` após os espaços. Distinguir `C = 1`, `C(I)`, `CALL` e `CONTINUE`.
- Usar as classes de [arvore.py](../src/arvore.py) com `line=` por nome. O parser mantém `Expr.dtype=None` e `Apply.kind=None`. O valor de `Const` é um `int`, `float`, `bool` ou `str`. Usar os símbolos Fortran em `Binary.op` e `Unary.op`.
- Para a base, da prioridade mais baixa à mais alta, considerar `.OR.`, `.AND.`, `.NOT.`, comparações, soma e subtração, multiplicação e divisão, sinais unários e parênteses. Distinguir sinal de subtração em `N-1` do expoente em `1.0E-3`.
- Um `Program` contém o principal e as unidades definidas depois do primeiro `END`. `Unit.params` conserva a ordem dos parâmetros. Só uma `FUNCTION` tem `returns`. Cada nome declarado origina um `Decl`. Um escalar usa `size=None` e um array de comprimento 1 usa `size=1`.
- Representar `A(I)`, `F(I)` e `MOD(N,2)` com `Apply`. A operação `CALL` é uma instrução separada. `READ` recebe destinos e `PRINT` recebe expressões por ordem.
- O label de uma instrução fica em `Stmt.label`. Um `Goto` guarda o destino em `destination`. `IF (OK) GOTO 20` é um `If` com um `Goto` em `then_body` e `else_body=[]`. Suportar também blocos aninhados com `THEN`, `ELSE` e `ENDIF`.
- O `CONTINUE` de fecho de `DO` fica apenas em `Do.end`, com a linha e o label reais. Não o duplicar no corpo nem substituir o label esperado em `Do.end_label`. `step=None` significa passo 1.

## 3. Semântica · Cheesy

`CheckedProgram` em `src/simbolos.py` reúne a árvore e um dicionário `scopes` por nome de unidade. `Scope.symbols` associa cada nome a um `Symbol`. `Scope.labels` associa o número de label à linha da definição.

1. Recolher os cabeçalhos, declarações, parâmetros e labels, incluindo nos blocos. Permitir referências para a frente. Rejeitar redeclarações e labels duplicados no âmbito. Reatribuir valores é permitido.
2. Validar os corpos e preencher `dtype` em todas as expressões, incluindo destinos e índices. Conservar a ordem das declarações. Resolver `Apply.kind` como `ARRAY`, `FUNCTION` ou `INTRINSIC`. Introduzir `Cast` só quando necessário.
3. Um destino é um escalar ou um elemento de array. Exigir dimensão positiva, índice inteiro e índices constantes em `1..N`. Conferir os pares `DO` e `CONTINUE` e a existência de cada destino de `GOTO` na mesma unidade.

| Construção | Regra |
|---|---|
| `INTEGER` e `REAL` | `5 / 2` dá 2 e `5 / 2.0` dá 2.5. Em aritmética e comparações mistas, converter primeiro o operando inteiro para real. |
| Atribuição numérica | Converter o valor completo ao tipo do destino. Com `R` real, `R = 5 / 2` dá 2.0. |
| `LOGICAL` | Comparações numéricas devolvem um lógico. Operadores lógicos e `IF` exigem lógicos. Distinguir `bool` de `int` em Python. |
| `STRING` | Tipo interno de literais de texto para `PRINT`. |
| `MOD` | Operação intrínseca sobre duas expressões inteiras por valor. |
| Subprogramas | Verificar assinatura e ordem dos argumentos. Passar escalares ou elementos de array por referência. `CALL` invoca sub-rotinas. |

O nome de uma função declarado no principal, como `CONVRT`, indica o tipo do resultado e não ocupa uma segunda variável global. Na função, o seu nome identifica o símbolo `RESULT` com a linha do cabeçalho. Os parâmetros usam `PARAMETER` e as restantes variáveis `VARIABLE`. Ver [dobro.f](../tests/casos/dobro.f) e [troca.f](../tests/casos/troca.f).

## 4. Máquina virtual · Jet e zyndek

O Jet mantém o mapa físico de memória separado de `Scope`. Em `src/memoria.py`, `mapa_memoria(unidade, res)` recebe uma `Unit` e o `CheckedProgram`. Devolve a base, as posições das variáveis, os pares dos parâmetros e o número de células a reservar. O resultado de uma função tem posição negativa e não entra nesse total.

Reservar globais antes de `START` e locais a partir de `FP[0]`. Cada expressão deixa um valor. Cada instrução normal termina sem temporários pendentes. Distinguir labels internos e labels Fortran por unidade.

- Arrays unidimensionais contíguos. Corrigir o índice apenas no gerador, usando `posição inicial + (i - 1)`. A regra é a mesma para leitura, atribuição e passagem por referência.
- No `DO` inteiro avaliar início, limite e passo uma vez na entrada. O limite é inclusivo. Inverter a comparação para passo negativo e impedir passo zero. Saltar para o `CONTINUE` terminal deve passar pelo incremento.
- Ler um valor de cada vez. Usar 0 e 1 para lógicos na VM e no I/O. Em `PRINT` conservar o texto, separar valores numéricos adjacentes por um espaço e emitir `WRITELN` no fim.
- Confirmar a divisão com sinais na EWVM oficial. Fortran trunca em direção a zero. Evitar substituir divisões e restos negativos por operações Python sem validar a equivalência.

### Chamadas por referência

O Jet prepara um bloco de instruções por argumento. Cada bloco coloca na pilha a base e depois o deslocamento. `LOADN` recebe esse par e `STOREN` recebe o par seguido do valor. Reencaminhar um parâmetro preserva o par original.

O zyndek mantém `src/chamadas.py`. `emit_call(label, refs, returns)` reserva uma célula para o resultado de uma função, emite os blocos de referência pela ordem dos argumentos, emite `PUSHA` e `CALL` e retira apenas os argumentos. Sem retorno, `returns=None`.

| Chamada | `param_offsets(index, count)` relativos a FP | Resultado |
|---|---|---|
| `DOBRO(X)` | X em −2 e −1 | `result_offset(1)` dá −3 |
| `TROCA(X,Y)` | X em −4 e −3, Y em −2 e −1 | Sem célula de resultado |

O Jet usa estes auxiliares para aceder aos argumentos, colocar o resultado no local reservado e emitir `RETURN`. Estas decisões são convenções do grupo. Alterações à convenção da pilha afetam ambos os módulos.

## 5. Diagnósticos e verificação

Lançar [CompileError(phase, line, message)](../src/erros.py) com fase `lexical`, `syntax`, `semantic` ou `codegen`. Indicar a linha a partir de 1 e uma causa concreta. Para EOF inesperado, referir a última linha relevante. A CLI imprime ficheiro, linha, fase, mensagem e contexto em `stderr`. Num erro de compilação, a CLI termina e conserva a saída anterior. Os códigos de saída são 0 em sucesso, 1 em erro de compilação ou ficheiro e 2 para argumentos inválidos.

Os comandos de [desenvolvimento independente](../README.md) comparam árvores usando tipos exatos. O caso `erro_nome` é sintaticamente válido. Só a semântica rejeita `Y` na linha 3. Em `par`, a entrada 4 imprime `x=4` e a entrada 5 acrescenta uma linha inicial `Impar!`. Para a entrega, guardar os programas, entradas, código gerado e resultados observados na EWVM.
