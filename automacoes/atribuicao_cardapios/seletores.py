"""XPaths da Esteira do HubCX. Anotações originais em xpaths.txt."""

# Colunas
XPATH_FILA = '//*[@id="root"]/div/div[1]/main/div/div/div[3]/div/div[5]/div[2]'
XPATH_MONTAGEM = '//*[@id="root"]/div/div[1]/main/div/div/div[3]/div/div[6]/div[2]'
XPATH_MONTADO = '//*[@id="root"]/div/div[1]/main/div/div/div[3]/div/div[7]/div[2]'

# Dentro de cada card da listagem
XPATH_NOME_RELATIVO = "./div[3]/span[2]"
# Campo de tamanho. Testados em ordem; o primeiro que existir é usado.
# Em montagem e Montado: div[5]. div[4] fica como alternativa.
XPATHS_TAMANHO_RELATIVO = ["./div[5]/span[2]/select", "./div[4]/span[2]/select"]

# Card aberto
XPATH_RESPONSAVEL = '//*[@id="root"]/div/div[1]/main/div/div/div[5]/div/div[2]/div[2]/div[2]/div/select'
XPATH_FECHAR_CARD = '//*[@id="root"]/div/div[1]/main/div/div/div[5]/div/div[1]/div[2]/button'
