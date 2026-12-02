import unicodedata


def normalizar(texto):
    """Minúsculas, sem acentos e sem espaços nas pontas."""
    texto = unicodedata.normalize("NFD", str(texto).lower())
    return "".join(
        caractere for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    ).strip()
