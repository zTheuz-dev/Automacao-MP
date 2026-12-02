"""
Um ciclo da atribuição automática: abrir a Esteira -> analisar -> atribuir.

Roda dentro do robô (robo.py), fora do Streamlit: não depende de nenhuma aba
do painel estar aberta. O resultado fica no dicionário `estado`, que o robô
grava em dados/status.json para o painel mostrar.
"""

from datetime import datetime

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    InvalidSessionIdException,
    NoSuchElementException,
    NoSuchWindowException,
    SessionNotCreatedException,
    TimeoutException,
)

from core.armazenamento import registrar_historico, registrar_log
from core.config import URL_HUBCX
from core.navegador import pagina_de_login
from core.notificacao import notificar_windows

from .analise import acessar_esteira, analisar_esteira
from .execucao import executar_atribuicoes


def estado_inicial():
    return {
        "analise": None,
        "mensagem": "Aguardando o primeiro ciclo.",
        "erro": None,
        "horario": None,
        "atribuidos_total": 0,
        "ultima_atribuicao": None,  # {"horario": "HH:MM:SS", "quantidade": n}
        "login_necessario": False,
    }


def _resumo_tecnico(erro):
    """Tipo do erro + primeira linha da mensagem, sem o stacktrace."""
    texto = str(getattr(erro, "msg", None) or erro).split("Stacktrace:")[0]
    texto = " ".join(texto.split())[:300]
    return f"{type(erro).__name__}: {texto or '(sem mensagem)'}"


def explicar_erro(erro, navegador):
    """Traduz o erro do Selenium numa mensagem que diz o que aconteceu e o que fazer."""
    driver = navegador.driver
    if driver is not None and pagina_de_login(driver):
        return "Login necessário: o HubCX pediu login. Clique em Fazer login no menu lateral."

    texto = str(erro).lower()
    try:
        url = driver.current_url if driver is not None else ""
    except Exception:
        url = ""
    onde = f" (página: {url})" if url else ""

    if isinstance(erro, ElementClickInterceptedException):
        return f"Um pop-up do HubCX ficou na frente{onde}. O próximo ciclo tenta de novo."
    if isinstance(erro, TimeoutException):
        return ("O HubCX demorou demais para carregar a Esteira"
                f"{onde}. Pode ser lentidão, internet ou login expirado. "
                "Se repetir, clique em Fazer login.")
    if isinstance(erro, SessionNotCreatedException) or "session not created" in texto:
        return ("O Chrome da automação não conseguiu abrir (perfil em uso ou Chrome travado). "
                "O próximo ciclo tenta de novo.")
    if isinstance(erro, NoSuchElementException):
        return f"Não achei um elemento esperado na Esteira{onde}. O layout do HubCX pode ter mudado."
    if isinstance(erro, (NoSuchWindowException, InvalidSessionIdException)) or \
            "disconnected" in texto or "no such window" in texto or "invalid session" in texto:
        navegador.encerrar(registrar=False)
        return "O Chrome da automação foi fechado ou travou. Ele será reaberto no próximo ciclo."
    if "net::err" in texto:
        return f"Sem conexão com o HubCX{onde}. Confira a internet; o próximo ciclo tenta de novo."
    return f"Erro inesperado ao ler a Esteira{onde}: {_resumo_tecnico(erro)}"


def rodar_ciclo(navegador, capacidade, estado):
    """Um ciclo completo. Atualiza `estado` no lugar."""
    estado["horario"] = datetime.now().strftime("%H:%M:%S")

    try:
        driver = navegador.garantir_site(URL_HUBCX)
        acessar_esteira(driver)  # abre /esteira direto (já atualiza a página)
        analise = analisar_esteira(driver, capacidade)
    except Exception as erro:
        mensagem = explicar_erro(erro, navegador)
        estado["mensagem"] = "Ciclo com erro."
        login = mensagem.startswith("Login necessário")
        # Avisa no Windows só na primeira vez que o login cair (não a cada ciclo).
        if login and not estado.get("login_necessario"):
            notificar_windows("Automação parada", "O HubCX pediu login. Abra o painel e clique em Fazer login.")
        estado["login_necessario"] = login
        # Só registra no log quando o erro muda, para não encher o log a cada 10 s.
        if mensagem != estado.get("erro"):
            registrar_log(mensagem, "erro")
            registrar_log(f"Detalhe técnico: {_resumo_tecnico(erro)}", "erro")
        estado["erro"] = mensagem
        return

    if estado.get("erro"):
        registrar_log("Esteira lida normalmente de novo.", "sucesso")
    estado["analise"] = analise
    estado["erro"] = None
    estado["login_necessario"] = False

    if analise["carga_desconhecida"]:
        estado["mensagem"] = "Bloqueado: há card seu com tamanho não identificado."
        return
    if not analise["selecionados"]:
        estado["mensagem"] = (
            f'Nada a atribuir. Carga {analise["carga_atual"]}/{analise["capacidade_maxima"]}.'
        )
        return

    registrar_log(
        f'{len(analise["selecionados"])} card(s) escolhido(s) para atribuir '
        f'(carga {analise["carga_atual"]}/{analise["capacidade_maxima"]}).'
    )
    atribuidos, mensagem = executar_atribuicoes(driver, analise, log=registrar_log)
    estado["mensagem"] = mensagem
    estado["atribuidos_total"] += atribuidos
    if atribuidos:
        estado["ultima_atribuicao"] = {
            "horario": datetime.now().strftime("%H:%M:%S"),
            "quantidade": atribuidos,
        }
        notificar_windows(
            "Cardápio atribuído",
            f"{atribuidos} card(s) atribuído(s) para você. {mensagem.split('. ', 1)[-1]}",
        )
        registrar_historico("Atribuição automática", mensagem, atribuidos)
        # Relê a Esteira para o painel mostrar a carga já atualizada.
        try:
            estado["analise"] = analisar_esteira(driver, capacidade)
        except Exception:
            pass
