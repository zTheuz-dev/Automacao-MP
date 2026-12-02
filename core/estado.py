"""
Ligações do painel (Streamlit) com o robô.

O painel não roda automação nenhuma: ele grava configurações e comandos em
dados/ (core/armazenamento.py) e mostra o que o robô gravou.
"""

import streamlit as st

from core import armazenamento as arm
from core.armazenamento import registrar_historico, registrar_log  # noqa: F401 (reexport)

# Chave de cada automação ativável dentro de controle.json.
_CHAVES_CONTROLE = {"atribuicao_cardapios": "atribuicao"}


def automacao_ativa(chave):
    secao = _CHAVES_CONTROLE.get(chave)
    return bool(secao and arm.ler_controle().get(secao, {}).get("ativa"))


def toggle_automacao(chave, rotulo="Automação ativa"):
    """Botão de ligar/desligar: grava no controle.json, que o robô lê a cada segundo."""
    secao = _CHAVES_CONTROLE[chave]
    ativa = automacao_ativa(chave)
    widget = f"toggle_{chave}"
    # Mantém o botão igual ao arquivo (ex.: o robô reiniciou e desligou).
    st.session_state[widget] = ativa

    def _ao_trocar():
        arm.alterar_controle(f"{secao}.ativa", bool(st.session_state[widget]))

    st.toggle(rotulo, key=widget, on_change=_ao_trocar)
    return automacao_ativa(chave)


def controle_numerico(rotulo, caminho_chave, **kwargs):
    """number_input que lê e grava direto no controle.json."""
    secao, campo = caminho_chave.split(".")
    widget = f"ctl_{secao}_{campo}"
    st.session_state[widget] = int(arm.ler_controle()[secao][campo])

    def _ao_trocar():
        arm.alterar_controle(caminho_chave, int(st.session_state[widget]))

    return st.number_input(rotulo, key=widget, on_change=_ao_trocar, **kwargs)


def robo_info():
    """(rodando?, dados do robô no status.json)."""
    return arm.robo_rodando(), arm.ler_status().get("robo", {})
