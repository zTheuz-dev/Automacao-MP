"""
Leitura dos cards da Esteira.

Cada coluna é lida inteira numa única consulta ao Chrome (JavaScript), e cada
card recebe o XPath completo (<coluna>/div[N]) para ser clicado depois.
"""

import time

from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from core.texto import normalizar

from .config import NOME_RESPONSAVEL, PONTOS
from .seletores import XPATH_NOME_RELATIVO, XPATHS_TAMANHO_RELATIVO


_JS_LER_COLUNA = """
const [xpathColuna, xpathNome, xpathsTamanho] = arguments;
const avaliar = (xp, ctx, tipo) => document.evaluate(xp, ctx || document, null, tipo, null);
const coluna = avaliar(xpathColuna, null, XPathResult.FIRST_ORDERED_NODE_TYPE).singleNodeValue;
if (!coluna) return null;
const cards = avaliar('./div', coluna, XPathResult.ORDERED_NODE_SNAPSHOT_TYPE);
const lidos = [];
for (let i = 0; i < cards.snapshotLength; i++) {
  const card = cards.snapshotItem(i);
  const nome = avaliar(xpathNome, card, XPathResult.FIRST_ORDERED_NODE_TYPE).singleNodeValue;
  let tamanho = null;
  for (const xp of xpathsTamanho) {
    const sel = avaliar(xp, card, XPathResult.FIRST_ORDERED_NODE_TYPE).singleNodeValue;
    if (sel) { const op = sel.options[sel.selectedIndex]; tamanho = op ? op.text : ''; break; }
  }
  lidos.push({
    texto: (card.innerText || '').trim(),
    responsavel: (nome ? nome.textContent : '').split(/\\s+/).join(' ').trim(),
    tamanho: tamanho,
  });
}
return lidos;
"""


def _tamanho_pelo_texto(texto):
    if texto is None:
        return None
    texto = normalizar(texto)
    for tamanho in PONTOS:
        if tamanho in texto:
            return tamanho
    return None


def _sem_responsavel(item):
    """
    Card livre se o campo do responsável estiver vazio ou disser "Sem responsável".
    Também aceita o texto aparecendo em qualquer parte do card.
    """
    responsavel = " ".join(normalizar(item["responsavel"]).split())
    if not item["texto"]:
        return False  # card vazio / não carregou
    return (
        not responsavel
        or "sem responsavel" in responsavel
        or "sem responsavel" in " ".join(normalizar(item["texto"]).split())
    )


def ler_coluna_rapido(driver, xpath_coluna, tempo_estavel=0.6, tempo_maximo=10):
    """
    Lê TODOS os cards da coluna numa única consulta ao Chrome (bem mais rápido que
    card a card). Rola a coluna até o fim para carregar tudo e só aceita a leitura
    quando a quantidade de cards fica igual por `tempo_estavel` segundos.
    Devolve, na ordem da tela, dicts com: xpath, vazio, responsavel, tamanho,
    sem_responsavel e _texto (texto completo, fica só em memória).
    """
    WebDriverWait(driver, 25).until(
        EC.presence_of_element_located((By.XPATH, xpath_coluna))
    )
    inicio = time.monotonic()
    ultima, estavel_desde, lidos = -1, time.monotonic(), []

    while time.monotonic() - inicio < tempo_maximo:
        try:
            coluna = driver.find_element(By.XPATH, xpath_coluna)
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight;", coluna)
        except (NoSuchElementException, StaleElementReferenceException):
            pass
        lidos = driver.execute_script(
            _JS_LER_COLUNA, xpath_coluna, XPATH_NOME_RELATIVO, XPATHS_TAMANHO_RELATIVO
        ) or []
        if len(lidos) != ultima:
            ultima, estavel_desde = len(lidos), time.monotonic()
        elif time.monotonic() - estavel_desde >= tempo_estavel:
            break
        time.sleep(0.2)

    try:
        coluna = driver.find_element(By.XPATH, xpath_coluna)
        driver.execute_script("arguments[0].scrollTop = 0;", coluna)
    except (NoSuchElementException, StaleElementReferenceException):
        pass

    return [
        {
            "xpath": f"{xpath_coluna}/div[{i}]",
            "vazio": not item["texto"],
            "responsavel": item["responsavel"],
            "tamanho": _tamanho_pelo_texto(item["tamanho"]),
            "sem_responsavel": _sem_responsavel(item),
            "_texto": item["texto"],
        }
        for i, item in enumerate(lidos, start=1)
    ]


def e_do_responsavel(dados):
    """Comparação exata (ignorando só acentos/maiúsculas/espaços) com NOME_RESPONSAVEL."""
    return normalizar(dados["responsavel"]) == normalizar(NOME_RESPONSAVEL)
