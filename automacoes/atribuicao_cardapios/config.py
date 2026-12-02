"""Parâmetros de negócio da atribuição de cardápios."""

from core.config import env

# Seu nome EXATAMENTE como aparece no HubCX (definido no .env).
NOME_RESPONSAVEL = env("NOME_RESPONSAVEL", "Seu Nome Completo")
CAPACIDADE_PADRAO = 7

# De quantos em quantos segundos a atribuição automática verifica a Esteira.
INTERVALO_PADRAO = 10

PONTOS = {
    "pequeno": 1,
    "medio": 2,
    "grande": 3,
    # Cards marcados como "Sem tamanho" contam como 1 ponto e podem ser atribuídos.
    "sem tamanho": 1,
}

# Posição do responsável no select (option[8] -> índice 7 no Selenium).
INDICE_OPCAO_RESPONSAVEL = 7
