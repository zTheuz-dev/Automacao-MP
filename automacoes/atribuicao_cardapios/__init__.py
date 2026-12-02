from core.registro import Automacao

AUTOMACAO = Automacao(
    chave="atribuicao_cardapios",
    titulo="Atribuição de cardápios",
    descricao=(
        "Enquanto ativa, verifica a Esteira sozinha e atribui a você "
        "os cards sem responsável que couberem na capacidade."
    ),
    categoria="HubCX",
    tecnologia="Python + Selenium",
    icone=":material/assignment_ind:",
    pagina="automacoes/atribuicao_cardapios/pagina.py",
)
