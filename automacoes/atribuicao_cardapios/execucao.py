"""Execução das atribuições no HubCX."""

import time

from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from core.texto import normalizar

from .cards import ler_coluna_rapido
from .config import INDICE_OPCAO_RESPONSAVEL, NOME_RESPONSAVEL, PONTOS
from .seletores import XPATH_FECHAR_CARD, XPATH_FILA, XPATH_RESPONSAVEL


def fechar_card(driver):
    WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, XPATH_FECHAR_CARD))
    ).click()
    # Segue assim que o card fechar (antes eram 0,5 s fixos).
    try:
        WebDriverWait(driver, 3).until(
            EC.invisibility_of_element_located((By.XPATH, XPATH_RESPONSAVEL))
        )
    except TimeoutException:
        pass


def _fechar_sem_erro(driver):
    try:
        fechar_card(driver)
    except Exception:
        pass


def atribuir_um_card(driver, tamanho_desejado, log=lambda mensagem, tipo="info": None):
    """
    Relê a fila e procura um card sem responsável do tamanho desejado.
    Ao abrir o card, confirma o responsável no select antes de atribuir.
    """
    wait = WebDriverWait(driver, 20)
    nome_curto = normalizar(" ".join(NOME_RESPONSAVEL.split()[:2]))

    for dados in ler_coluna_rapido(driver, XPATH_FILA):
        xpath_card = dados["xpath"]
        try:
            if dados["vazio"] or not dados["sem_responsavel"]:
                continue
            if dados["tamanho"] != tamanho_desejado:
                continue

            texto = dados["_texto"]
            log(f"Abrindo card da fila ({tamanho_desejado}).")
            driver.find_element(By.XPATH, xpath_card).click()
            campo = wait.until(
                EC.visibility_of_element_located((By.XPATH, XPATH_RESPONSAVEL))
            )

            opcao_atual = " ".join(normalizar(Select(campo).first_selected_option.text).split())
            livre = (
                not opcao_atual
                or "sem responsavel" in opcao_atual
                or "selecione" in opcao_atual
                or opcao_atual in ("-", "—")
            )
            if not livre:
                log(f"Card pulado: ao abrir, o responsável já era '{opcao_atual}'.", "aviso")
                fechar_card(driver)
                continue

            # Escolhe pelo NOME (a posição na lista muda quando entra/sai alguém).
            select = Select(campo)
            alvo = normalizar(NOME_RESPONSAVEL)
            indice = next(
                (i for i, op in enumerate(select.options) if normalizar(op.text).strip() == alvo),
                INDICE_OPCAO_RESPONSAVEL,
            )
            select.select_by_index(indice)
            log(f"Card aberto; selecionado '{select.options[indice].text}'. Aguardando salvar...")

            # O HubCX salva automaticamente; aguarda a confirmação.
            wait.until(
                lambda navegador: nome_curto in normalizar(
                    Select(
                        navegador.find_element(By.XPATH, XPATH_RESPONSAVEL)
                    ).first_selected_option.text
                )
            )

            fechar_card(driver)
            return True, texto

        except StaleElementReferenceException:
            return False, "O card foi atualizado durante a tentativa."
        except TimeoutException:
            _fechar_sem_erro(driver)
            return False, "Tempo esgotado ao abrir ou confirmar o card."
        except Exception as erro:
            _fechar_sem_erro(driver)
            return False, str(erro)

    return False, f"Nenhum card sem responsável do tamanho {tamanho_desejado} encontrado."


def executar_atribuicoes(driver, analise, log=lambda mensagem, tipo="info": None):
    if analise["carga_desconhecida"]:
        return 0, "Execução cancelada: há card do responsável com tamanho não identificado."

    atribuidos = 0
    carga_atual = analise["carga_atual"]

    for candidato in analise["selecionados"]:
        tamanho = candidato["tamanho"]

        if carga_atual + PONTOS[tamanho] > analise["capacidade_maxima"]:
            break

        sucesso, mensagem = atribuir_um_card(driver, tamanho, log)
        if not sucesso:
            log(f"Atribuição interrompida: {mensagem}", "erro")
            break

        atribuidos += 1
        carga_atual += PONTOS[tamanho]
        log(f"Card atribuído ({tamanho}, {PONTOS[tamanho]} ponto(s)).", "sucesso")

    return atribuidos, (
        f"{atribuidos} card(s) atribuído(s). "
        f"Carga final: {carga_atual}/{analise['capacidade_maxima']}."
    )
