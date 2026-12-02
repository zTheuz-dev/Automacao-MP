import streamlit as st

from automacoes import AUTOMACOES
from core import armazenamento as arm
from core.estado import automacao_ativa, robo_info

st.title("Visão geral")
st.caption("Acompanhe e execute suas automações em um único painel.")

rodando, robo = robo_info()
ativaveis = [a for a in AUTOMACOES if a.ativavel]
ativas = sum(automacao_ativa(a.chave) for a in ativaveis)

col1, col2, col3 = st.columns(3)
col1.metric("Automações ativas", f"{ativas}/{len(ativaveis)}", border=True)
col2.metric("Robô", "Rodando" if rodando else "Parado", border=True)
col3.metric("Chrome", (robo.get("chrome") or "fechado").capitalize() if rodando else "Fechado", border=True)

st.subheader("Automações")

for automacao in AUTOMACOES:
    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown(f"**{automacao.titulo}**", width="stretch")
            if not automacao.ativavel:
                st.badge("Sob demanda", icon=":material/touch_app:", color="gray")
            elif automacao_ativa(automacao.chave):
                st.badge("Ativa", icon=":material/check_circle:", color="orange")
            else:
                st.badge("Desativada", icon=":material/pause_circle:", color="gray")
        st.write(automacao.descricao)
        st.caption(f"Categoria: {automacao.categoria} · Tecnologia: {automacao.tecnologia}")
        st.page_link(automacao.pagina, label="Abrir automação", icon=":material/arrow_forward:")

st.caption(f"Execuções registradas: {len(arm.ler_historico())}")
