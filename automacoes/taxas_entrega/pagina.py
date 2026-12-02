"""Página da automação: Taxas de entrega."""

import streamlit as st

from automacoes.taxas_entrega import AUTOMACAO
from automacoes.taxas_entrega.entrada import formatar_km, formatar_taxa, ler_taxas
from automacoes.taxas_entrega.execucao import url_do_cliente
from automacoes.taxas_entrega.prompt_ia import PROMPT_IA
from core import armazenamento as arm
from core.estado import robo_info

EXEMPLO = '[\n  {"km": 1, "taxa": 5.00},\n  {"km": 2, "taxa": 6.50},\n  {"km": 3, "taxa": 8.00}\n]'

st.title(AUTOMACAO.titulo)
st.caption("Cole o ID do cliente e o JSON das taxas por km, confira a tabela e cadastre.")

with st.container(horizontal=True, vertical_alignment="bottom"):
    id_cliente = st.text_input(
        "ID do cliente",
        placeholder="Ex.: 14623",
        max_chars=12,
        key="taxas_id_cliente",
        width=220,
    ).strip()
    with st.popover("Prompt para a IA", icon=":material/smart_toy:"):
        st.caption("Copie, cole na IA com a mensagem do cliente e cole a resposta abaixo.")
        st.code(PROMPT_IA, language="markdown", wrap_lines=True)

id_valido = id_cliente.isdigit()
if id_cliente and not id_valido:
    st.error("O ID do cliente deve conter apenas números.")

texto_taxas = st.text_area(
    "JSON das taxas",
    placeholder=EXEMPLO,
    height=200,
    key="taxas_texto",
)

taxas, erros = ler_taxas(texto_taxas)

if texto_taxas.strip().upper().startswith("DÚVIDA"):
    st.warning("A IA respondeu com uma dúvida. Confira a mensagem do cliente antes de continuar.")
elif erros:
    for erro in erros:
        st.error(erro)
elif taxas:
    st.dataframe(
        [
            {
                "Faixa": f'{formatar_km(t["de_km"])} até {formatar_km(t["km"])} km',
                "Km cadastrado": formatar_km(t["km"]),
                "Taxa (R$)": formatar_taxa(t["taxa"]),
            }
            for t in taxas
        ],
        hide_index=True,
    )
    st.caption("Kms seguidos com a mesma taxa foram juntados numa faixa só.")

pronto = id_valido and bool(taxas) and not erros

rotulo = (
    f"Cadastrar {len(taxas)} faixa(s) no cliente {id_cliente}"
    if pronto else "Cadastrar taxas"
)

rodando, _ = robo_info()
if not rodando:
    st.warning("O robô não está rodando; o cadastro só começa quando ele estiver ligado.")

pedido_atual = st.session_state.get("taxas_pedido")
em_andamento = bool(pedido_atual) and (arm.ler_pedido_taxas(pedido_atual) or {}).get(
    "estado") in ("pendente", "andamento")

if st.button(rotulo, icon=":material/play_arrow:", type="primary", width="stretch",
             disabled=not pronto or em_andamento):
    # Quem cadastra é o robô (único dono do Chrome). Aqui só criamos o pedido.
    st.session_state.taxas_pedido = arm.criar_pedido_taxas(id_cliente, taxas)


@st.fragment(run_every=2)
def acompanhar_pedido():
    pedido_id = st.session_state.get("taxas_pedido")
    if not pedido_id:
        return
    pedido = arm.ler_pedido_taxas(pedido_id)
    if not pedido:
        return
    rotulo_pedido = f'Cliente {pedido["id_cliente"]}: {pedido["mensagem"]}'
    if pedido["estado"] in ("pendente", "andamento"):
        st.progress(pedido["feitas"] / max(pedido["total"], 1), text=rotulo_pedido)
    elif pedido["estado"] == "concluido":
        st.success(rotulo_pedido)
    else:
        st.error(rotulo_pedido)
        st.caption("Veja os detalhes em Histórico > Log de atividades.")


acompanhar_pedido()

if id_valido:
    st.caption(f"Link do CRM: {url_do_cliente(id_cliente)}")
