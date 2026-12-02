"""Parâmetros da automação de taxas de entrega."""

from core.config import URL_CRM

URL_CLIENTE_CRM = URL_CRM + "/detalhesCliente?clientId={id}"

# Separador decimal digitado no campo de KM, se o km tiver casas decimais.
# (O campo de taxa tem máscara de moeda e recebe só dígitos: 8,50 -> "850".)
SEPARADOR_DECIMAL = ","

# Espera (segundos) depois de clicar em cadastrar, antes da próxima taxa.
PAUSA_ENTRE_TAXAS = 1.0
