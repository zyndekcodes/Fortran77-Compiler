# Arquitetura e convenções do compilador

O compilador está a ser desenvolvido para traduzir programas em Fortran 77 de formato livre para código da máquina virtual EWVM. A árvore sintática abstrata (AST) representa o programa desde a análise sintática até à geração de código.

A versão atual inclui as estruturas da AST e da tabela de símbolos, o cálculo das posições de memória, os auxiliares de chamada, a interface de linha de comandos e os testes de referência. As regras seguintes especificam também o comportamento previsto para as etapas ainda por implementar.

## 1. Percurso de um programa

### Exemplo de referência

A linha 3 de [soma.f](../tests/casos/soma.f) contém a atribuição `x = 2 + 3`. O exemplo permite seguir o mesmo identificador ao longo da compilação.

| Etapa | Representação esperada |
|---|---|
| Análise léxica | O nome `x` passa a `X` e mantém a indicação da linha 3. |
| Análise sintática | O nó `Assign` tem como destino `Name("X", line=3)` e como valor um nó `Binary` que soma os literais 2 e 3. |
| Análise semântica | A entrada `scopes["SOMA"].symbols["X"]` identifica a declaração da linha 2. Tanto o destino como a soma têm tipo `INTEGER`. |
| Geração de código | A variável `X` ocupa a posição `GP[0]`. O `PRINT` da linha 4 deve escrever 5 e mudar de linha. |

O comando `python -m tests.testar ver soma` mostra o programa, as duas árvores de referência e a saída esperada. Estes dados são definidos nos testes e podem ser consultados sem executar o compilador ou a EWVM.

### Interfaces

| Módulo em `src/` | Função | Operação |
|---|---|---|
| `lexer.py` | `lexer()` | Cria um analisador léxico com `ply.lex` e inicia a contagem das linhas em 1. |
| `parser.py` | `parse(source: str) -> Program` | Consome os tokens com `ply.yacc` e constrói a AST de todo o ficheiro. |
| `semantica.py` | `analyze(program: Program) -> CheckedProgram` | Valida nomes, rótulos e tipos. Pode anotar a árvore recebida. |
| `otimizador.py` | `optimize(checked: CheckedProgram) -> CheckedProgram` | Transforma a árvore anotada, preservando o comportamento do programa. |
| `gerador.py` | `generate(checked: CheckedProgram) -> str` | Atribui endereços e emite o programa EWVM em texto. |
| `main.py` | `main(argv=None) -> int` | Lê o ficheiro, coordena as etapas, apresenta diagnósticos e escreve a saída. |

Só a interface de linha de comandos lê e escreve os ficheiros da compilação, em UTF-8. Cada compilação tem estado próprio. Os módulos de `src/` são independentes dos testes.

O comando de compilação previsto é `python fortran_compiler.py [-o saida.vm] [--ir] [-O] programa.f`. As opções podem ser consultadas com `python fortran_compiler.py --help`.

- Sem `-o`, a extensão do ficheiro de entrada é substituída por `.vm`.
- Sem `-O`, a árvore validada segue diretamente para o gerador. Com `-O`, o otimizador recebe uma cópia para preservar a árvore original.
- A opção `--ir` apresenta a representação intermédia que segue para o gerador.

## 2. Análise léxica e sintática

### Formato do código-fonte

Cada linha contém, no máximo, uma instrução. São aceites terminações LF e CRLF e uma última linha sem quebra final. Fora dos literais de texto, os espaços e as tabulações separam tokens e são ignorados. As linhas vazias e os comentários mantêm a numeração original do ficheiro para efeitos de diagnóstico.

A classificação das palavras reservadas ocorre depois da leitura do nome completo. Os identificadores e os operadores são normalizados para maiúsculas. Os literais de texto conservam o conteúdo original.

Fora de aspas, `!` inicia um comentário. Um `C` ou `c` isolado no início lógico da linha também inicia um comentário, exceto quando o carácter seguinte, ignorando espaços, é `=` ou `(`. Assim, `C = 1` e `C(I)` continuam a ser código. Em `CALL` e `CONTINUE`, o `C` faz parte da palavra.

### Estrutura da AST

As classes de [arvore.py](../src/arvore.py) usam `dataclass`. Os campos herdados `line`, `label` e `dtype` são passados por nome. O uso de `default_factory=list` cria uma lista independente para cada nó.

- `Program` contém o programa principal e as unidades definidas após o primeiro `END`. `Unit.params` conserva a ordem dos parâmetros. Só uma `FUNCTION` tem um tipo de retorno em `returns`.
- Cada nome declarado origina um `Decl`. Em `INTEGER X, A(1)`, o escalar `X` tem `size=None` e o array `A` tem `size=1`.
- `Const.value` é um `int`, `float`, `bool` ou `str`. Os campos `Binary.op` e `Unary.op` preservam os símbolos dos operadores de Fortran.
- `A(I)`, `F(I)` e `MOD(N,2)` têm a mesma forma sintática e são representados por `Apply`. O parser deixa `Expr.dtype` e `Apply.kind` a `None` até à análise semântica.
- `CALL` é uma instrução própria. `READ` recebe destinos e `PRINT` recebe expressões, pela ordem em que aparecem no programa.

A precedência, da menor para a maior, é `.OR.`, `.AND.`, `.NOT.`, comparações, soma e subtração, multiplicação e divisão, sinais unários e parênteses. Em `N-1`, o sinal representa uma subtração. Em `1.0E-3`, faz parte do expoente.

### Controlo de fluxo

O rótulo de uma instrução fica em `Stmt.label` e o destino de um salto em `Goto.destination`. A instrução `IF (OK) GOTO 20` corresponde a um nó `If` com um `Goto` em `then_body` e `else_body=[]`. A mesma estrutura representa blocos aninhados com `THEN`, `ELSE` e `ENDIF`.

Em [ciclo.f](../tests/casos/ciclo.f), `Do.end_label` guarda o rótulo 10 indicado no `DO` da linha 4. O `CONTINUE` da linha 6 aparece apenas em `Do.end`, com a sua linha e o seu rótulo. Manter os dois dados permite detetar rótulos de fecho incorretos. O valor `step=None` indica o passo 1.

## 3. Análise semântica

O resultado da análise é um `CheckedProgram`, definido em [simbolos.py](../src/simbolos.py). Contém a árvore anotada e um dicionário `scopes` indexado pelo nome de cada unidade. Em cada âmbito, `Scope.symbols` associa os nomes aos respetivos símbolos e `Scope.labels` associa os rótulos às linhas em que foram definidos.

A análise está organizada em duas passagens.

1. **Recolha de definições.** A primeira passagem regista cabeçalhos, declarações, parâmetros e rótulos, incluindo os rótulos de blocos aninhados. Deteta redeclarações e rótulos repetidos no mesmo âmbito. Uma variável já declarada pode receber novos valores.
2. **Validação dos corpos.** A segunda passagem verifica as referências e preenche `dtype` em todas as expressões, incluindo destinos e índices. Determina se cada `Apply` representa um acesso a um array (`ARRAY`), uma chamada a uma função (`FUNCTION`) ou uma operação intrínseca (`INTRINSIC`). A ordem das declarações mantém-se na AST.

Assim, em [par.f](../tests/casos/par.f), o `GOTO 20` da linha 6 pode ser validado mesmo que o rótulo só apareça na linha 8. Cada salto tem de apontar para um rótulo da mesma unidade. Nos ciclos, o rótulo do `CONTINUE` tem de coincidir com o indicado no `DO`.

### Tipos e conversões

| Construção | Regra |
|---|---|
| Aritmética e comparações | Se um operando for `INTEGER` e o outro `REAL`, o inteiro é convertido antes da operação. Assim, `5 / 2` dá 2 e `5 / 2.0` dá 2.5. |
| Atribuição numérica | A conversão para o tipo do destino aplica-se ao resultado da expressão. Se `R` for real, `R = 5 / 2` atribui 2.0 a `R`. |
| `LOGICAL` | As comparações numéricas produzem valores lógicos. Os operadores lógicos e a condição de um `IF` exigem valores lógicos. |
| `STRING` | Tipo interno dos literais de texto usados em `PRINT`. |
| `MOD` | Operação intrínseca que recebe duas expressões inteiras por valor. |
| Arrays | A dimensão tem de ser positiva e o índice tem de ser inteiro. Um índice constante tem de pertencer ao intervalo de 1 a `N`, inclusive. |

Um nó `Cast` assinala uma conversão necessária. Em [misto.f](../tests/casos/misto.f), o literal 5 conserva o tipo `INTEGER` e o `Cast` que o envolve tem tipo `REAL`. Os destinos de atribuição e de leitura podem ser variáveis escalares ou elementos de arrays.

### Funções e sub-rotinas

Em [dobro.f](../tests/casos/dobro.f), a declaração `INTEGER X, DOBRO` no programa principal indica o tipo do resultado de `DOBRO`. Só `X` ocupa uma célula global. Dentro da função, `DOBRO` identifica o resultado (`RESULT`) e a sua linha de definição é a do cabeçalho. O campo `Symbol.role` distingue ainda os parâmetros (`PARAMETER`) das restantes variáveis (`VARIABLE`).

A análise verifica o número, a ordem e os tipos dos argumentos de cada chamada. As funções podem aparecer em expressões e `CALL` invoca uma sub-rotina. Os argumentos passados por referência têm de ser escalares ou elementos de arrays.

## 4. Geração de código EWVM

### Organização da memória

A função `mapa_memoria(unidade, res)` de [memoria.py](../src/memoria.py) recebe uma `Unit` e o `CheckedProgram`. Calcula as posições pela ordem das declarações e mantém os endereços separados da tabela de símbolos. O resultado é uma estrutura `Memoria` com quatro campos.

| Campo | Significado |
|---|---|
| `base` | `GP` no programa principal e `FP` nas funções e sub-rotinas. |
| `pos` | Posição inicial de cada variável e, nas funções, posição do resultado. |
| `refs` | Par de posições de cada parâmetro passado por referência. |
| `total` | Número de células a reservar para as variáveis da unidade. Os parâmetros e o resultado já estão na pilha. |

O espaço das variáveis globais é reservado antes de `START`. As variáveis locais começam em `FP[0]`. Cada array unidimensional ocupa células contíguas. Só na geração de código se ajusta o índice de Fortran, com a fórmula `posição inicial + (i - 1)`. A mesma fórmula aplica-se à leitura, à escrita e à passagem por referência.

### Chamadas por referência

Uma referência ocupa duas células na pilha. A primeira guarda a base e a segunda o deslocamento. A instrução `LOADN` recebe este par e `STOREN` recebe o par seguido do valor a guardar. Quando um parâmetro é passado a outro subprograma, o par original é reutilizado.

A função `emit_call(label, refs, returns)` de [chamadas.py](../src/chamadas.py) gera a sequência de chamada.

1. Para uma função, reserva uma célula para o resultado com `PUSHF 0.0` se o tipo for `REAL` ou `PUSHI 0` nos restantes casos. Para uma sub-rotina, `returns=None` e não há reserva.
2. Emite um bloco de instruções por argumento, pela ordem da chamada. Cada bloco coloca na pilha a base e o deslocamento.
3. Emite `PUSHA` com o endereço do subprograma e depois `CALL`.
4. Após o retorno, retira duas células por argumento. Se a chamada for a uma função, o resultado fica no topo da pilha.

As posições relativas a `FP` são calculadas por `param_offsets(index, count)` e `result_offset(count)`. O índice do primeiro parâmetro é 0.

| Chamada no programa principal | Posições dos parâmetros no subprograma | Resultado | Após o retorno |
|---|---|---|---|
| [`DOBRO(X)`](../tests/casos/dobro.f) | `N` em −2 e −1 | −3 | `POP 2` |
| [`CALL TROCA(A, B)`](../tests/casos/troca.f) | `X` em −4 e −3, `Y` em −2 e −1 | Sem resultado | `POP 4` |

Em `DOBRO`, a atribuição `DOBRO = N * 2` guarda o valor na posição −3 antes de `RETURN`. Em `TROCA`, escrever em `X` e `Y` altera diretamente os valores de `A` e `B` no programa principal.

### Execução das instruções

- Cada expressão deixa um valor na pilha. No fim de uma instrução não ficam temporários pendentes. Os rótulos gerados internamente distinguem-se dos rótulos Fortran de cada unidade.
- No `DO` inteiro, o início, o limite e o passo são avaliados uma vez à entrada. O limite é inclusivo. Um passo negativo inverte a comparação e um passo nulo é inválido. Um salto para o `CONTINUE` de fecho passa pelo incremento.
- A leitura processa um valor de cada vez. Os valores lógicos são representados por 0 e 1 na EWVM e nas operações de entrada e saída. O `PRINT` conserva o texto, separa valores numéricos adjacentes por um espaço e termina com `WRITELN`.
- A divisão inteira em Fortran trunca em direção a zero. A equivalência da divisão e do resto com operandos negativos ainda requer validação na EWVM oficial, incluindo nos cálculos feitos durante a otimização.

## 5. Diagnósticos e testes

Os erros de compilação usam [`CompileError(phase, line, message)`](../src/erros.py). A fase pode ser `lexical`, `syntax`, `semantic` ou `codegen`. A numeração das linhas começa em 1. Um fim de ficheiro inesperado remete para a última linha relevante.

A interface de [main.py](../src/main.py) escreve em `stderr` o ficheiro, a linha, a fase, a causa e, quando disponível, a linha de código. Um erro de compilação preserva o ficheiro de saída anterior. O código de saída é 0 em caso de sucesso, 1 em caso de erro de compilação ou de ficheiro e 2 para argumentos inválidos.

Os testes correm a partir da raiz do projeto com `python -m unittest discover -v`.

- [arvores.py](../tests/arvores.py) fornece a árvore sintática de cada um dos oito exemplos através de `raw(caso)`. [anotadas.py](../tests/anotadas.py) fornece a árvore anotada e os símbolos dos sete casos válidos através de `checked(caso)`.
- [comparar.py](../tests/comparar.py) verifica a estrutura, os valores e os tipos exatos. Assim distingue `True`, `1` e `1.0`, que em Python são iguais numa comparação com `==`.
- [erro_nome.f](../tests/casos/erro_nome.f) é sintaticamente válido. O diagnóstico esperado é um erro semântico na linha 3, onde aparece o nome `Y` sem declaração.
- [test_cli.py](../tests/test_cli.py) simula as etapas de compilação e usa ficheiros temporários para verificar a leitura, a escrita e o tratamento de erros.

O ficheiro [ewvm.py](../tests/ewvm.py) define as saídas esperadas para comparação com a execução na máquina virtual. Por exemplo, em `par.f`, a entrada 4 deve produzir `x=4`. Com a entrada 5, a primeira linha deve conter `Impar!` e a segunda `x=5`. A validação de cada caso na EWVM requer o programa Fortran, a entrada, o ficheiro `.vm` gerado e a saída observada.
