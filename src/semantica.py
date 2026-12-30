from .erros import CompileError
from .simbolos import Scope, Symbol , CheckedProgram , Program
from .arvore import Const, Name , Binary, Assign, Print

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


def validar_Binary(expr,scope):

    """Valida os dois operandos e determina o tipo da operação."""

    validar_expr(expr.left,scope)
    validar_expr(expr.right,scope)
    if expr.op == '+' and expr.left.dtype == "INTEGER" and expr.right.dtype == "INTEGER":
        expr.dtype = "INTEGER"
    else:
        raise NotImplementedError(f"Tipos incompativeis {type(expr).__name__}")

    
def validar_expr(expr,scope):

    """Encaminha cada expressão para a função que a valida."""

    if isinstance(expr,Const): validar_Const(expr)
    elif isinstance(expr,Name): validar_Name(expr,scope)
    elif isinstance(expr,Binary):validar_Binary(expr,scope)
    else:
        raise NotImplementedError(f"Falta tratar {type(expr).__name__}")


def validar_Assign(stmt,scope):

    """Valida os dois lados de uma atribuição e compara os seus tipos."""

    validar_expr(stmt.value,scope)
    validar_expr(stmt.target,scope)
    if stmt.target.dtype != stmt.value.dtype:
        raise NotImplementedError(f"Falta converter {stmt.value.dtype} para {stmt.target.dtype}")

def validar_Print(stmt,scope):

    """Valida todas as expressões de um PRINT."""

    for e in stmt.items:
        validar_expr(e,scope)

def validar_instrucao(stmt,scope):

    """Encaminha cada instrução para a função que a valida."""

    if isinstance(stmt,Assign): validar_Assign(stmt,scope)
    elif isinstance(stmt,Print): validar_Print(stmt,scope)
    else:
        raise NotImplementedError(f"Falta tratar {type(stmt)}")    

def analyze(program):

    """Analisa todas as unidades e devolve o programa com os tipos e as tabelas."""

    unidades = [program.main] + program.subprograms
    scopes = {}

    for u in unidades:
        scopes[u.name] = recolher(u)
    for u in unidades:
        for d in u.body:
            validar_instrucao(d,scopes[u.name])
    return CheckedProgram(program = program , scopes = scopes)