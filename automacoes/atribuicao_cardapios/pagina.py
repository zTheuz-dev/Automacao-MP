"""Página da automação: Atribuição de cardápios (quem executa é o robô)."""

import streamlit as st

from automacoes.atribuicao_cardapios import AUTOMACAO
from core import armazenamento as arm
from core.estado import controle_numerico, robo_info, toggle_automacao

# ---------------------------------------------------------
# Cabeçalho + controles (gravam em dados/controle.json)
# ---------------------------------------------------------

with st.container(horizontal=True, vertical_alignment="center"):
    st.title(AUTOMACAO.titulo, width="stretch")
    ativa = toggle_automacao(AUTOMACAO.chave, "Atribuição automática")

st.caption(
    "Ligada, o robô verifica a Esteira sozinho e atribui os cards sem responsável que "
    "couberem na sua capacidade. Funciona com o painel minimizado ou até fechado."
)

with st.container(horizontal=True, vertical_alignment="bottom"):
    controle_numerico(
        "Capacidade máxima de pontos", "atribuicao.capacidade",
        min_value=1, max_value=100, step=1, width=240,
    )
    controle_numerico(
        "Verificar a cada (segundos)", "atribuicao.intervalo",
        min_value=10, max_value=1800, step=5, width=240,
    )
    st.button(
        "Verificar agora",
        icon=":material/refresh:",
        disabled=not ativa,
        on_click=arm.enviar_comando,
        args=("verificar_agora",),
    )

st.caption("Pequeno = 1 · Médio = 2 · Grande = 3 · Sem tamanho = 1")

# ---------------------------------------------------------
# Situação (lê o status gravado pelo robô a cada 3 s)
# ---------------------------------------------------------


@st.fragment(run_every=3)
def situacao():
    rodando, robo = robo_info()
    s = arm.ler_status().get("atribuicao", {})
    analise = s.get("analise")

    st.divider()
    if not rodando:
        st.error("O robô não está rodando, então nada será atribuído. "
                 "Ele inicia sozinho às 10:00 (ou rode iniciar_automacao.ps1).",
                 title="Robô parado")
        return
    if not arm.ler_controle()["atribuicao"]["ativa"]:
        st.info("Ligue a Atribuição automática para começar.", icon=":material/power_settings_new:")
    elif robo.get("modo_login"):
        st.warning("Pausada enquanto o login está aberto. Clique em Login feito no menu lateral.")
    elif s.get("erro"):
        st.error(s["erro"], title=f'Último ciclo com erro ({s.get("horario") or "—"})')
    elif s.get("horario"):
        st.success(s["mensagem"], title=f'Última verificação às {s["horario"]}')
    else:
        st.info("Aguardando o primeiro ciclo...", icon=":material/hourglass_top:")

    ultima = s.get("ultima_atribuicao")
    if ultima:
        st.caption(
            f':material/assignment_turned_in: Última atribuição às {ultima["horario"]} '
            f'({ultima["quantidade"]} card(s)) · Total atribuído desde que o robô iniciou: '
            f'{s.get("atribuidos_total", 0)}'
        )
    else:
        st.caption(":material/hourglass_empty: Nenhum card atribuído desde que o robô iniciou.")

    if not analise:
        return

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Em montagem", analise["em_montagem"], border=True)
    m2.metric("Na fila", analise["fila"], border=True)
    m3.metric("Cardápios montados", analise["montados"], border=True)
    m4.metric("Sua carga", f'{analise["carga_atual"]}/{analise["capacidade_maxima"]}', border=True)

    motivos = analise.get("motivos_fila") or []
    if motivos:
        st.subheader("Cards na fila")
        st.caption("Por que cada card da fila foi ou não atribuído para você.")
        st.dataframe(motivos, hide_index=True)

    st.subheader("Cardápios que estou fazendo")
    st.caption("Cards em Cardápio montado aparecem na lista, mas não contam na carga.")
    if analise["meus_cards"]:
        st.dataframe(analise["meus_cards"], hide_index=True)
    else:
        st.info("Nenhum card com o seu nome foi encontrado.")

    with st.expander("Diagnóstico da leitura", icon=":material/troubleshoot:"):
        st.caption(
            "Quantos cards foram lidos em cada coluna e quais nomes apareceram no campo "
            "de quem está fazendo. Só conta como seu se o nome for exatamente igual."
        )
        for item in analise["diagnostico"]:
            st.markdown(f'**{item["coluna"]}**: {item["cards_lidos"]} card(s) lido(s)')
            st.dataframe(
                [{"Quem está fazendo": nome, "Cards": qtd} for nome, qtd in item["responsaveis"].items()],
                hide_index=True,
            )
        st.markdown(f'**Sem responsável na fila**: {len(analise["candidatos"])} card(s)')


situacao()
