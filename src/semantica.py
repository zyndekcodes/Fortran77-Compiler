from .erros import CompileError
from .simbolos import Scope, Symbol , CheckedProgram
from .arvore import Const, Name , Binary, Assign, Print , Apply , Cast

def recolher(unidade): 
    
    """Cria a tabela de símbolos de uma unidade a partir das suas declarações."""

    decl = unidade.declarations
    s = Scope()
    for d in decl:
        if d.name in s.symbols:
            raise CompileError("semantic",d.line,f"{d.name} já declarada")
        s.symbols[d.name] =  Symbol(dtype=d.dtype ,line =d.line ,size=d.size)
    return s  

    
def validar_Const(expr):

    """Preenche o tipo de uma constante a partir do seu valor."""

    if type(expr.value) == int: expr.dtype = "INTEGER"
    elif type(expr.value) == float: expr.dtype = "REAL"
    elif type(expr.value) == str: expr.dtype = "STRING"
    elif type(expr.value) == bool: expr.dtype = "LOGICAL"


def validar_Name(expr,scope):

    """Verifica se a variável foi declarada e preenche o seu tipo."""

    if expr.name not in scope.symbols:
        raise CompileError("semantic",expr.line,f"{expr.name} não foi declarado")
    symbols = scope.symbols[expr.name]
    expr.dtype = symbols.dtype


def validar_Binary(expr,scope,subs):

    """Valida os dois operandos e determina o tipo da operação."""

    validar_expr(expr.left,scope,subs)
    validar_expr(expr.right,scope,subs)

    # Trata as expressoes que têm resultados numericos nas laterais e operador que suporta esses tipos 
    if (expr.left.dtype in ("INTEGER","REAL")) and (expr.right.dtype in ("INTEGER","REAL")) and (expr.op in ('+','-','/','*','.EQ.','.NE.','.LT.','.LE.','.GT.','.GE.')):

        if expr.left.dtype != expr.right.dtype: 

            if expr.left.dtype == "INTEGER": expr.left = Cast(expr.left, line=expr.left.line, dtype="REAL")
            if expr.right.dtype == "INTEGER": expr.right = Cast(expr.right, line=expr.right.line, dtype="REAL")

        expr.dtype = expr.left.dtype

        if expr.op in ('.EQ.','.NE.','.LT.','.LE.','.GT.','.GE.'):

            expr.dtype = "LOGICAL"

    # Rrata expressoes com operador logico que implicam laterais logicas (And e Or)
    elif expr.left.dtype == "LOGICAL" and expr.right.dtype == "LOGICAL" and expr.op in ('.AND.','.OR.'):
        expr.dtype = "LOGICAL"
    else:
        raise CompileError("semantic",expr.line,f"{expr.op} não aceita {expr.left.dtype} e {expr.right.dtype}")

def validar_Apply(expr, scope,subs):
    """Valida os argumentos e determina se é um acesso a um array."""

    for a in expr.args:
        validar_expr(a, scope,subs)

    simbolo = scope.symbols.get(expr.name)
    unit = subs.get(expr.name)

    if simbolo and simbolo.size is not None:
        expr.kind = "ARRAY"
        expr.dtype = simbolo.dtype

        # Verificação do índice
        if len(expr.args) != 1: # so pode ter um tamanho
            raise CompileError("semantic", expr.line, f"{expr.name} precisa de exatamente um índice")

        indice = expr.args[0]

        if indice.dtype != "INTEGER": # argumento de A tem de ser um integer
            
            raise CompileError("semantic", expr.line, f"O índice de {expr.name} é {indice.dtype} e devia ser INTEGER")

        if isinstance(indice, Const) and (indice.value < 1 or indice.value > simbolo.size): # valor para a chamada do array tem de estar entre os limites do tamanho dele
            raise CompileError("semantic", expr.line, f"Índice {indice.value} fora dos limites de {expr.name} (1 a {simbolo.size})")
        
    elif expr.name == "MOD": # depois adicionar o outros tipos possiveis que o mod do fortran suporta 

        if len(expr.args) != 2 : raise CompileError("semantic", expr.line , f"MOD só pode ter exatamente 2 argumentos" )
        else:
            for e in expr.args:
                if e.dtype != "INTEGER": raise CompileError("semantic",expr.line,f"MOD apenas aceita dois integers")

        expr.kind = "INTRINSIC"
        expr.dtype = "INTEGER"

    elif unit and unit.kind == "FUNCTION":

        if len(expr.args) != len(unit.params) : raise CompileError("semantic" , expr.line , f"Numero de argumentos é diferente do numero de parametros ")

        expr.kind = "FUNCTION"
        expr.dtype = unit.returns
    else:
        raise CompileError("semantic",expr.line,f"Nao foi declarada {expr.name}")
    
def validar_expr(expr,scope,subs):

    """Encaminha cada expressão para a função que a valida."""

    if isinstance(expr,Const): validar_Const(expr)
    elif isinstance(expr,Name): validar_Name(expr,scope)
    elif isinstance(expr,Binary):validar_Binary(expr,scope,subs)
    elif isinstance(expr,Apply):validar_Apply(expr,scope,subs)
    else:
        raise NotImplementedError(f"Falta tratar {type(expr).__name__}")


def validar_Assign(stmt,scope,subs):

    """Valida os dois lados de uma atribuição e compara os seus tipos."""

    validar_expr(stmt.value,scope,subs)
    validar_expr(stmt.target,scope,subs)
    if stmt.target.dtype != stmt.value.dtype:
        raise NotImplementedError(f"Falta converter {stmt.value.dtype} para {stmt.target.dtype}")

def validar_Print(stmt,scope,subs):

    """Valida todas as expressões de um PRINT."""

    for e in stmt.items:
        validar_expr(e,scope,subs)

def validar_instrucao(stmt,scope,subs):

    """Encaminha cada instrução para a função que a valida."""

    if isinstance(stmt,Assign): validar_Assign(stmt,scope,subs)
    elif isinstance(stmt,Print): validar_Print(stmt,scope,subs)
    else:
        raise NotImplementedError(f"Falta tratar {type(stmt).__name__}")    

def analyze(program):

    """Analisa todas as unidades e devolve o programa com os tipos e as tabelas."""

    unidades = [program.main] + program.subprograms
    scopes = {}
    subs = {}
    for s in program.subprograms:
        subs[s.name] = s

    for u in unidades:
        scopes[u.name] = recolher(u)
    for u in unidades:
        for d in u.body:
            validar_instrucao(d,scopes[u.name],subs)
    return CheckedProgram(program = program , scopes = scopes)