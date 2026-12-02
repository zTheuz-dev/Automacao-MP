from core.registro import Automacao

AUTOMACAO = Automacao(
    chave="taxas_entrega",
    titulo="Taxas de entrega",
    descricao=(
        "Abre o cliente no CRM, entra no gestor e cadastra as taxas de entrega "
        "por km a partir de uma lista (JSON ou uma taxa por linha)."
    ),
    categoria="CRM / Gestor",
    tecnologia="Python + Selenium",
    icone=":material/local_shipping:",
    pagina="automacoes/taxas_entrega/pagina.py",
    ativavel=False,
)
