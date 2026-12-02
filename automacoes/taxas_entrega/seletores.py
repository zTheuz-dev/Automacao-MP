"""XPaths do CRM e do gestor do cliente."""

# CRM -> detalhes do cliente
XPATH_ACOES_RAPIDAS = '//*[@id="rc-tabs-0-panel-0"]/div/div[2]/div/div/div/article'
# Posição padrão do "Acessar prod" (usada só se não achar o botão pelo texto).
XPATH_BOTAO_GESTOR ='//*[@id="rc-tabs-0-panel-0"]/div/div[2]/div/div/div/article/button[7]'

# Gestor -> menu lateral
XPATH_MENU_LATERAL = '//*[@id="body"]/section[2]/aside/aside/article/ul/li[4]/a'
XPATH_MENU_DELIVERY = '//*[@id="sidebar-delivery"]'

# Gestor -> Taxas de Entrega -> aba "Distância" (precisa clicar antes de cadastrar)
XPATH_ABA_DISTANCIA = '//*[@id="body"]/section[2]/main/ui-view/div[2]/div[1]/div/ul/li[2]/a'

# Gestor -> formulário de taxas de entrega
_FORM = '//*[@id="body"]/section[2]/main/ui-view/div[2]/div[1]/div/div[2]/div[3]/div'
XPATH_CAMPO_KM = f"{_FORM}/div[1]/div[2]/input"
XPATH_CAMPO_TAXA = f"{_FORM}/div[2]/div[1]/input"
XPATH_BOTAO_CADASTRAR = f"{_FORM}/div[2]/button"
