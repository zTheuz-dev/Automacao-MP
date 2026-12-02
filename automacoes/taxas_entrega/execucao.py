"""Robô: CRM -> gestor do cliente -> Delivery -> cadastro das taxas."""

import time

from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from core.texto import normalizar

from .config import PAUSA_ENTRE_TAXAS, SEPARADOR_DECIMAL, URL_CLIENTE_CRM
from .entrada import digitos_taxa, formatar_km, formatar_taxa
from .seletores import (
    XPATH_ABA_DISTANCIA,
    XPATH_ACOES_RAPIDAS,
    XPATH_BOTAO_CADASTRAR,
    XPATH_BOTAO_GESTOR,
    XPATH_CAMPO_KM,
    XPATH_CAMPO_TAXA,
    XPATH_MENU_DELIVERY,
    XPATH_MENU_LATERAL,
)


def _sem_log(mensagem, tipo="info"):
    pass


def url_do_cliente(id_cliente):
    return URL_CLIENTE_CRM.format(id=id_cliente)


def _clicar(driver, xpath, espera=20):
    elemento = WebDriverWait(driver, espera).until(
        EC.element_to_be_clickable((By.XPATH, xpath))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", elemento)
    elemento.click()
    return elemento


def _achar_acessar_prod(driver, log, espera=30):
    """
    Procura o botão "Acessar prod" dentro de Ações rápidas pelo TEXTO
    (a posição button[7] pode mudar). Se não achar pelo texto, tenta button[7].
    """
    # Busca em qualquer lugar da página (o id rc-tabs-N muda) e confere a cada 0,3 s:
    # assim que o botão existir, clica na hora.
    fim = time.monotonic() + espera
    while time.monotonic() < fim:
        for botao in driver.find_elements(By.XPATH, "//button"):
            try:
                texto = " ".join(normalizar(botao.get_attribute("textContent") or "").split())
                if "acessar prod" in texto and botao.is_displayed() and botao.is_enabled():
                    return botao
            except WebDriverException:
                continue
        reserva = driver.find_elements(By.XPATH, XPATH_BOTAO_GESTOR)
        if reserva and "acessar prod" in normalizar(reserva[0].get_attribute("textContent") or ""):
            return reserva[0]
        time.sleep(0.3)

    raise RuntimeError(
        "Não encontrei o botão 'Acessar prod' na página do cliente no CRM "
        f"(página: {driver.current_url}). Confira o ID do cliente e o login do CRM."
    )


def abrir_gestor(driver, id_cliente, log=_sem_log):
    """Abre o cliente no CRM e clica no botão do gestor (troca de aba se abrir outra)."""
    driver.get(url_do_cliente(id_cliente))
    log(f"CRM aberto para o cliente {id_cliente}.")

    abas_antes = set(driver.window_handles)
    botao = _achar_acessar_prod(driver, log)
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", botao)
    try:
        botao.click()
    except WebDriverException:
        # Algo por cima do botão: clica via JavaScript.
        driver.execute_script("arguments[0].click();", botao)
    log("Clicou em Acessar prod.")

    try:
        WebDriverWait(driver, 20).until(lambda d: len(d.window_handles) > len(abas_antes))
        nova_aba = (set(driver.window_handles) - abas_antes).pop()
        driver.switch_to.window(nova_aba)
        # Espera o gestor terminar de carregar antes de procurar o menu.
        WebDriverWait(driver, 30).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        time.sleep(2)
        log(f"Gestor aberto em nova aba: {driver.current_url}")
    except TimeoutException:
        log("Gestor aberto na mesma aba.")


def abrir_delivery(driver, log=_sem_log):
    """Abre Taxas de Entrega e seleciona a aba Distância."""
    _abrir_taxas_de_entrega(driver, log)
    _clicar(driver, XPATH_ABA_DISTANCIA)
    time.sleep(1)
    log("Aba Distância selecionada.")


def _abrir_taxas_de_entrega(driver, log):
    """Tenta clicar direto em #sidebar-delivery; se não der, abre o menu lateral antes."""
    try:
        _clicar(driver, XPATH_MENU_DELIVERY, espera=8)
        log("Clicou direto em Delivery (sem abrir o menu).")
        return
    except Exception:
        log("Delivery não estava clicável direto; abrindo o menu lateral.")

    _clicar(driver, XPATH_MENU_LATERAL)
    time.sleep(0.5)
    _clicar(driver, XPATH_MENU_DELIVERY)
    log("Delivery aberto pelo menu lateral.")


def _preencher(driver, xpath, valor):
    campo = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, xpath))
    )
    campo.click()
    campo.send_keys(Keys.CONTROL, "a")
    campo.send_keys(Keys.DELETE)
    campo.send_keys(valor)


def cadastrar_taxa(driver, km, taxa):
    _preencher(driver, XPATH_CAMPO_KM, formatar_km(km, SEPARADOR_DECIMAL))
    # Campo com máscara de moeda: digita só os dígitos (R$ 8,50 -> "850").
    _preencher(driver, XPATH_CAMPO_TAXA, digitos_taxa(taxa))
    _clicar(driver, XPATH_BOTAO_CADASTRAR)

    # Se o formulário limpar o campo km após cadastrar, segue na hora;
    # caso contrário, espera a pausa configurada.
    try:
        WebDriverWait(driver, 5).until(
            lambda d: not d.find_element(By.XPATH, XPATH_CAMPO_KM).get_attribute("value")
        )
    except TimeoutException:
        pass
    time.sleep(PAUSA_ENTRE_TAXAS)


def _fechar_abas_extras(driver):
    """Deixa só a primeira aba (o gestor abre em aba nova a cada cadastro)."""
    try:
        abas = driver.window_handles
        for aba in abas[1:]:
            driver.switch_to.window(aba)
            driver.close()
        driver.switch_to.window(abas[0])
    except Exception:
        pass


def executar_cadastro(driver, id_cliente, taxas, log=_sem_log, progresso=None):
    """
    Faz o fluxo completo. Para na primeira falha.
    Retorna (quantidade_cadastrada, mensagem).
    """
    try:
        return _executar(driver, id_cliente, taxas, log, progresso)
    finally:
        _fechar_abas_extras(driver)


def _etapa(driver, nome, funcao, *args):
    """Roda um passo; se der erro, diz em qual passo parou e em qual página estava."""
    try:
        return funcao(*args)
    except RuntimeError:
        raise
    except Exception as erro:
        try:
            url = driver.current_url
            abas = len(driver.window_handles)
        except Exception:
            url, abas = "?", "?"
        motivo = (
            "o elemento não apareceu a tempo"
            if isinstance(erro, TimeoutException)
            else " ".join(str(getattr(erro, "msg", None) or erro).split("Stacktrace:")[0].split())[:200]
        )
        raise RuntimeError(
            f"Parou em '{nome}': {motivo}. Página atual: {url} (abas abertas: {abas})."
        ) from None


def _executar(driver, id_cliente, taxas, log, progresso):
    _fechar_abas_extras(driver)
    _etapa(driver, "abrir o cliente e clicar em Acessar prod", abrir_gestor, driver, id_cliente, log)
    _etapa(driver, "abrir Taxas de Entrega", _abrir_taxas_de_entrega, driver, log)
    _etapa(driver, "clicar na aba Distância", _clicar, driver, XPATH_ABA_DISTANCIA)
    time.sleep(1)
    log("Aba Distância selecionada.")

    cadastradas = 0
    for n, item in enumerate(taxas, start=1):
        km, taxa = item["km"], item["taxa"]
        try:
            cadastrar_taxa(driver, km, taxa)
        except Exception as erro:
            log(f"Falha na taxa {n} ({formatar_km(km)} km): {erro}", "erro")
            return cadastradas, (
                f"Parou na taxa {n} de {len(taxas)} ({formatar_km(km)} km). "
                f"{cadastradas} cadastrada(s) antes da falha."
            )

        cadastradas += 1
        log(f"Taxa cadastrada: {formatar_km(km)} km = R$ {formatar_taxa(taxa)}.", "sucesso")
        if progresso:
            progresso(cadastradas, len(taxas))

    return cadastradas, f"{cadastradas} taxa(s) cadastrada(s) para o cliente {id_cliente}."
