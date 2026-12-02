import streamlit as st

from core import armazenamento as arm

st.title("Histórico")
st.caption("Registros do robô. Ficam salvos mesmo depois de recarregar ou reiniciar.")


@st.fragment(run_every=5)
def registros():
    historico = arm.ler_historico()
    if historico:
        st.dataframe(historico, hide_index=True)
    else:
        st.info("Ainda não há execuções registradas.")

    logs = arm.ler_logs()
    if logs:
        st.subheader("Log de atividades")
        st.dataframe(logs, hide_index=True)


registros()
