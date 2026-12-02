# Painel de automações (HubCX + CRM)

Automações com Python + Selenium, controladas por um painel em Streamlit.

- **Atribuição de cardápios**: enquanto ligada, verifica a Esteira do HubCX a cada N segundos e atribui a você os cards sem responsável que cabem na sua capacidade (Pequeno = 1, Médio = 2, Grande = 3, Sem tamanho = 1). Avisa com uma notificação do Windows a cada atribuição.
- **Taxas de entrega**: abre o cliente no CRM, entra no gestor e cadastra as taxas por km a partir de um JSON.

## Como funciona

```
robo.py  ── processo escondido, único dono do Chrome
   │         faz a atribuição e os cadastros de taxas
   ▼
dados/   ── controle.json (configurações), comandos/, status.json, logs e histórico
   ▲
app.py   ── painel Streamlit: só mostra o status e grava as configurações e os comandos
```

Como o robô roda separado, a atribuição continua funcionando com o painel minimizado ou fechado. Ele sempre inicia com a atribuição **desligada**.

## Instalação

```powershell
pip install streamlit selenium pandas
copy .env.example .env   # e preencha com os seus dados
```

O `.env` guarda os endereços dos sistemas, o seu nome como aparece no HubCX e a pasta do perfil do Chrome. Ele não vai para o repositório.

## Uso

```powershell
.\iniciar_automacao.ps1   # sobe o robô e o painel (http://localhost:8501), escondidos
.\parar_automacao.ps1     # fecha o painel, o robô e o Chrome da automação
```

No primeiro uso, clique em **Fazer login** no painel, entre no HubCX e no CRM na janela que abrir e clique em **Login feito**. O login fica salvo no perfil do Chrome do robô.

Para iniciar e parar sozinho, crie no Agendador de Tarefas do Windows uma tarefa que roda `iniciar_automacao.ps1` às 10:00 e no logon, e outra que roda `parar_automacao.ps1` no fim do expediente.
