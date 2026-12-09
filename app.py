"""
Painel das automações. Rode com: streamlit run app.py

O painel só mostra e controla. Quem abre o Chrome e executa as automações é o
robô (robo.py), que roda separado. Assim a atribuição continua funcionando com
o painel minimizado, em segundo plano ou até fechado.
"""

import streamlit as st

from automacoes import AUTOMACOES
from core import armazenamento as arm
from core.estado import robo_info

st.set_page_config(
    page_title="Painel de automações",
    page_icon=":material/settings:",
    layout="wide",
    initial_sidebar_state="expanded",
)

arm.garantir_pastas()

pagina = st.navigation(
    {
        "": [
            st.Page("app_pages/visao_geral.py", title="Visão geral", icon=":material/dashboard:", default=True),
        ],
        "Automações": [
            st.Page(a.pagina, title=a.titulo, icon=a.icone, url_path=a.chave)
            for a in AUTOMACOES
        ],
        "Sistema": [
            st.Page("app_pages/historico.py", title="Histórico", icon=":material/history:"),
            st.Page("app_pages/configuracoes.py", title="Configurações", icon=":material/tune:"),
        ],
    }
)

# ---------------------------------------------------------
# Menu lateral: robô e Chrome
# ---------------------------------------------------------


def _iniciar_robo():
    from robo import iniciar_em_segundo_plano

    iniciar_em_segundo_plano()
    st.session_state.robo_pedido = True


def _ao_trocar_invisivel():
    arm.alterar_controle("chrome_invisivel", bool(st.session_state.chrome_invisivel))


with st.sidebar:
    st.caption("Painel de automações")

    st.session_state.chrome_invisivel = bool(arm.ler_controle().get("chrome_invisivel", True))
    st.toggle(
        "Chrome invisível",
        key="chrome_invisivel",
        on_change=_ao_trocar_invisivel,
        help="Roda o Chrome sem abrir janela. Desligue para acompanhar o robô.",
    )

    @st.fragment(run_every=3)
    def estado_robo():
        rodando, robo = robo_info()

        if robo.get("modo_login") and rodando:
            st.info("Faça login no HubCX e no CRM na janela do Chrome e clique abaixo.")
            st.button("Login feito", icon=":material/check:", type="primary", width="stretch",
                      on_click=arm.enviar_comando, args=("login_feito",))
        else:
            with st.container(horizontal=True):
                st.button("Fazer login", icon=":material/login:", width="stretch",
                          on_click=arm.enviar_comando, args=("fazer_login",), disabled=not rodando,
                          help="Abre o Chrome visível no HubCX e no CRM para fazer login.")
                st.button("Fechar Chrome", icon=":material/close:", width="stretch",
                          on_click=arm.enviar_comando, args=("fechar_chrome",),
                          disabled=not rodando or robo.get("chrome") == "fechado")

        if not rodando:
            st.badge("Robô parado", icon=":material/error:", color="red")
            st.button("Iniciar robô", icon=":material/play_arrow:", type="primary",
                      width="stretch", on_click=_iniciar_robo,
                      help="Sobe o robô escondido. Ele inicia com a atribuição desligada.")
            if st.session_state.get("robo_pedido"):
                st.caption("Iniciando... leva alguns segundos.")
            return
        st.session_state.pop("robo_pedido", None)

        st.badge(f'Robô rodando · Chrome {robo.get("chrome", "fechado")}',
                 icon=":material/smart_toy:", color="orange")
        if robo.get("tarefa"):
            st.caption(f':material/sync: {robo["tarefa"]}...')

    estado_robo()

pagina.run()
