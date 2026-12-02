import streamlit as st

from core import armazenamento as arm
from core.config import PERFIL_CHROME, VERSAO

st.title("Configurações")
st.caption("Parâmetros gerais do painel.")

st.markdown(
    f"**Versão:** {VERSAO}  \n"
    "**Interface:** Streamlit (só mostra e controla)  \n"
    "**Execução:** robô separado (`robo.py`) com Python + Selenium  \n"
    f"**Dados:** `{arm.PASTA}`"
)

st.info(
    "Quem executa as automações é o robô, que roda escondido e separado do painel. "
    "A atribuição continua funcionando com o painel minimizado ou fechado. "
    "O robô sempre inicia com a atribuição desligada; capacidade, intervalo, "
    "histórico e logs ficam salvos na pasta de dados."
)

st.subheader("Perfil do Chrome")
st.code(PERFIL_CHROME)
st.caption(
    "Só o robô usa esse perfil. Seu Chrome normal (outro perfil) pode ficar aberto "
    "à vontade, inclusive no HubCX."
)
