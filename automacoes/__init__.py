"""Cadastro de todas as automações do painel.

Para adicionar uma nova automação:
1. Crie uma pasta em automacoes/<nome_da_automacao>/ (use atribuicao_cardapios como modelo).
2. No __init__.py dela, defina AUTOMACAO = Automacao(...).
3. Importe e adicione na lista AUTOMACOES abaixo.
"""

from automacoes.atribuicao_cardapios import AUTOMACAO as ATRIBUICAO_CARDAPIOS
from automacoes.taxas_entrega import AUTOMACAO as TAXAS_ENTREGA

AUTOMACOES = [
    ATRIBUICAO_CARDAPIOS,
    TAXAS_ENTREGA,
]
