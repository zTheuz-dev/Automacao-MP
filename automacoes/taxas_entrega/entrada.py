"""
Leitura e validação da lista de taxas digitada no painel.

Formato aceito (JSON):
    [{"km": 1, "taxa": 5.00}, {"km": 2, "taxa": 6.50}]
Também aceita {"taxas": [...]} e as chaves "distancia"/"valor".
"""

import json
import re

CHAVES_KM = ("km", "distancia", "distância", "ate_km", "até_km")
CHAVES_TAXA = ("taxa", "valor", "preco", "preço")

_NUMERO = re.compile(r"\d+(?:[.,]\d+)*")


def _para_numero(valor):
    """Converte 5 / "5" / "5,50" / "R$ 1.234,56" / "5.5" em float."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return float(valor)

    texto = str(valor).strip()
    achado = _NUMERO.search(texto)
    if not achado:
        raise ValueError(f"'{valor}' não é um número")
    numero = achado.group()

    if "," in numero and "." in numero:
        # O separador que aparece por último é o decimal.
        if numero.rfind(",") > numero.rfind("."):
            numero = numero.replace(".", "").replace(",", ".")
        else:
            numero = numero.replace(",", "")
    else:
        numero = numero.replace(",", ".")
    return float(numero)


def _pegar(item, chaves):
    for chave in chaves:
        for k, v in item.items():
            if k.strip().lower() == chave:
                return v
    raise ValueError(f"faltando o campo {chaves[0]!r}")


def _ler_json(texto):
    dados = json.loads(texto)
    if isinstance(dados, dict):
        dados = dados.get("taxas", dados.get("faixas"))
    if not isinstance(dados, list):
        raise ValueError("o JSON precisa ser uma lista de taxas")

    taxas = []
    for n, item in enumerate(dados, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"item {n} do JSON não é um objeto {{km, taxa}}")
        try:
            taxas.append((n, _para_numero(_pegar(item, CHAVES_KM)), _para_numero(_pegar(item, CHAVES_TAXA))))
        except ValueError as erro:
            raise ValueError(f"item {n}: {erro}") from None
    return taxas


def ler_taxas(texto):
    """
    Retorna (taxas, erros).
    taxas: lista de {"km": float, "taxa": float} ordenada por km.
    erros: lista de mensagens; se não estiver vazia, não execute.
    """
    texto = (texto or "").strip()
    if not texto:
        return [], []

    # Remove cercas de código que a IA às vezes coloca (```json ... ```).
    texto = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", texto).strip()

    try:
        brutas = _ler_json(texto)
    except json.JSONDecodeError as erro:
        return [], [f"JSON inválido: {erro.msg} (linha {erro.lineno}, coluna {erro.colno})"]
    except ValueError as erro:
        return [], [str(erro)]

    erros = []
    vistos = set()
    for origem, km, taxa in brutas:
        if km <= 0:
            erros.append(f"item {origem}: km precisa ser maior que zero")
        if taxa < 0:
            erros.append(f"item {origem}: taxa não pode ser negativa")
        if km in vistos:
            erros.append(f"item {origem}: km {km:g} repetido")
        vistos.add(km)

    if not brutas:
        erros.append("nenhuma taxa encontrada")

    taxas = sorted(({"km": km, "taxa": taxa} for _, km, taxa in brutas), key=lambda t: t["km"])
    return agrupar_faixas(taxas), erros


def agrupar_faixas(taxas):
    """
    No gestor cada taxa vale "do km anterior até este km".
    Kms seguidos com a mesma taxa viram uma faixa só (fica o maior km).
    Ex.: 1=4,00 2=4,00 3=6,90 -> 2=4,00 3=6,90
    Também preenche "de_km" (início da faixa) para exibir.
    """
    agrupadas = []
    for item in taxas:
        if agrupadas and round(agrupadas[-1]["taxa"], 2) == round(item["taxa"], 2):
            agrupadas[-1]["km"] = item["km"]
        else:
            agrupadas.append(dict(item))

    inicio = 0.0
    for item in agrupadas:
        item["de_km"] = inicio
        inicio = item["km"]
    return agrupadas


def formatar_km(valor, separador=","):
    """3 -> "3" | 2.5 -> "2,5"."""
    if float(valor).is_integer():
        return str(int(valor))
    return f"{valor:.2f}".rstrip("0").replace(".", separador)


def formatar_taxa(valor, separador=","):
    """Para exibir: 5 -> "5,00" | 6.5 -> "6,50"."""
    return f"{valor:.2f}".replace(".", separador)


def digitos_taxa(valor):
    """
    Para digitar no campo de taxa do gestor, que tem máscara de moeda
    (preenche a partir dos centavos): 8.50 -> "850" | 5 -> "500" | 0 -> "0".
    """
    return str(round(valor * 100))
