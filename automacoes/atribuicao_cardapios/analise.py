"""Análise da Esteira e planejamento das atribuições."""

import time
from collections import Counter

from selenium.common.exceptions import ElementClickInterceptedException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from core.config import URL_HUBCX
from core.navegador import atualizar_se_nova_versao, fechar_popups, pagina_de_login

from .cards import e_do_responsavel, ler_coluna_rapido
from .config import PONTOS
from .seletores import XPATH_FILA, XPATH_MONTADO, XPATH_MONTAGEM

URL_ESTEIRA = f"{URL_HUBCX}/esteira"

# (nome exibido, xpath da coluna, conta na carga?)
COLUNAS = [
    ("Em montagem", XPATH_MONTAGEM, True),
    ("Fila de montagem", XPATH_FILA, True),
    ("Cardápio montado", XPATH_MONTADO, False),  # lido, mas não conta na carga
]


class LoginNecessario(Exception):
    pass


def _fila_aparece(driver, espera):
    """Espera a fila OU a tela de login (nesse caso desiste na hora, sem esperar 60 s)."""
    try:
        WebDriverWait(driver, espera, poll_frequency=0.5).until(
            lambda d: d.find_elements(By.XPATH, XPATH_FILA) or pagina_de_login(d)
        )
    except TimeoutException:
        return False
    if pagina_de_login(driver):
        raise LoginNecessario("O HubCX está na tela de login.")
    return True


def acessar_esteira(driver):
    """
    Abre a Esteira direto pelo link (isso também já atualiza a página).
    Antes clicava no menu pela POSIÇÃO do link, que às vezes caía em /materiais.
    """
    for tentativa in range(3):
        driver.get(URL_ESTEIRA)
        atualizar_se_nova_versao(driver)
        fechar_popups(driver)
        if _fila_aparece(driver, 20):
            return

        # Não carregou: tenta pelo link "Esteira" do menu (achado pelo endereço, não pela posição).
        links = driver.find_elements(By.XPATH, '//a[@href="/esteira"]')
        if links:
            try:
                links[0].click()
            except ElementClickInterceptedException:
                fechar_popups(driver)
            if _fila_aparece(driver, 10):
                return
        time.sleep(1)

    raise TimeoutException(f"A Esteira não carregou (página atual: {driver.current_url}).")


def ler_coluna(driver, xpath_coluna):
    """Lê todos os cards da coluna de uma vez (uma consulta ao Chrome)."""
    return ler_coluna_rapido(driver, xpath_coluna)


def _resumir_meus_cards(colunas_lidas):
    """
    Monta a lista dos seus cards SEM texto do cliente
    (coluna, posição, tamanho, pontos) e calcula a carga.
    """
    carga_atual = 0
    tamanhos = {tamanho: 0 for tamanho in PONTOS}
    carga_desconhecida = False
    meus_cards = []
    diagnostico = []

    for nome_coluna, conta_na_carga, cards in colunas_lidas:
        responsaveis = Counter()

        for posicao, dados in enumerate(cards, start=1):
            responsaveis[dados["responsavel"] or "(vazio)"] += 1
            if not e_do_responsavel(dados):
                continue

            tamanho = dados["tamanho"]
            meus_cards.append({
                "Coluna": nome_coluna,
                "Posição": posicao,
                "Tamanho": tamanho or "Não identificado",
                "Pontos": PONTOS.get(tamanho, 0),
                "Conta na carga": "Sim" if conta_na_carga else "Não",
            })

            if not conta_na_carga:
                continue
            if tamanho is None:
                carga_desconhecida = True
                continue
            carga_atual += PONTOS[tamanho]
            tamanhos[tamanho] += 1

        diagnostico.append({
            "coluna": nome_coluna,
            "cards_lidos": len(cards),
            "responsaveis": dict(responsaveis),
        })

    return carga_atual, tamanhos, carga_desconhecida, meus_cards, diagnostico


def _listar_candidatos(cards_fila):
    candidatos = []
    for indice, dados in enumerate(cards_fila, start=1):
        if dados["vazio"] or not dados["sem_responsavel"]:
            continue
        candidatos.append({
            "indice": indice,
            "tamanho": dados["tamanho"],
            "pontos": PONTOS.get(dados["tamanho"], 0),
        })
    return candidatos


def _selecionar(candidatos, capacidade_disponivel):
    validos = sorted(
        (item for item in candidatos if item["tamanho"] is not None),
        key=lambda item: item["pontos"],
    )
    selecionados = []
    pontos = 0
    for candidato in validos:
        if pontos + candidato["pontos"] <= capacidade_disponivel:
            selecionados.append(candidato)
            pontos += candidato["pontos"]
    return selecionados, pontos


def analisar_esteira(driver, capacidade_maxima):
    lidas = {
        nome: (conta, ler_coluna(driver, xpath))
        for nome, xpath, conta in COLUNAS
    }

    carga_atual, tamanhos, carga_desconhecida, meus_cards, diagnostico = _resumir_meus_cards(
        [(nome, conta, cards) for nome, (conta, cards) in lidas.items()]
    )
    cards_fila = lidas["Fila de montagem"][1]
    candidatos = _listar_candidatos(cards_fila)
    capacidade_disponivel = max(0, capacidade_maxima - carga_atual)

    if carga_desconhecida:
        selecionados, pontos_selecionados = [], 0
    else:
        selecionados, pontos_selecionados = _selecionar(candidatos, capacidade_disponivel)

    # Para cada card da fila, explica por que foi (ou não) atribuído.
    escolhidos = {item["indice"] for item in selecionados}
    motivos_fila = []
    for indice, dados in enumerate(cards_fila, start=1):
        tamanho = dados["tamanho"]
        if dados["vazio"]:
            motivo = "Card vazio (não carregou o conteúdo)."
        elif not dados["sem_responsavel"]:
            motivo = f'Já tem responsável: {dados["responsavel"] or "(nome não lido)"}.'
        elif carga_desconhecida:
            motivo = "Bloqueado: você tem um card com tamanho não identificado."
        elif tamanho is None:
            motivo = "Tamanho não identificado no card."
        elif indice in escolhidos:
            motivo = "Será atribuído neste ciclo."
        else:
            motivo = (
                f"Não cabe na capacidade: precisa de {PONTOS[tamanho]} ponto(s), "
                f"sobram {capacidade_disponivel}."
            )
        motivos_fila.append({
            "Posição na fila": indice,
            "Tamanho": tamanho or "Não identificado",
            "Responsável lido": dados["responsavel"] or "—",
            "Situação": motivo,
        })

    return {
        "em_montagem": len(lidas["Em montagem"][1]),
        "fila": len(cards_fila),
        "montados": len(lidas["Cardápio montado"][1]),
        "carga_atual": carga_atual,
        "quantidade_responsavel": len(meus_cards),
        "tamanhos_responsavel": tamanhos,
        "meus_cards": meus_cards,
        "diagnostico": diagnostico,
        "carga_desconhecida": carga_desconhecida,
        "capacidade_disponivel": capacidade_disponivel,
        "candidatos": candidatos,
        "motivos_fila": motivos_fila,
        "selecionados": selecionados,
        "pontos_selecionados": pontos_selecionados,
        "capacidade_maxima": capacidade_maxima,
    }
