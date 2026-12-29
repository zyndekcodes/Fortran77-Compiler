"""Entradas e saídas esperadas para a validação dos programas na EWVM."""

# O fim de cada PRINT conta como uma mudança de linha.
EXEMPLOS = {
    "soma": [("", "5\n")],
    "array": [("", "13\n")],
    "ciclo": [("", "6\n")],
    "misto": [("", "2.5\n")],
    "dobro": [("", "18\n")],
    "troca": [("", "9\n4\n")],
    "par": [
        ("4", "x=4\n"),
        ("5", "Impar!\nx=5\n"),
    ],
}
