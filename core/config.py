"""
Configurações gerais do painel (válidas para todas as automações).

Dados da empresa e pessoais (endereços dos sistemas, seu nome, perfil do Chrome)
ficam no arquivo .env, que NÃO vai para o GitHub. Veja o modelo em .env.example.
"""

from pathlib import Path

VERSAO = "3.0"


def _ler_env():
    valores = {}
    arquivo = Path(__file__).resolve().parent.parent / ".env"
    try:
        linhas = arquivo.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return valores
    for linha in linhas:
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        valores[chave.strip()] = valor.strip().strip('"').strip("'")
    return valores


_ENV = _ler_env()


def env(chave, padrao=""):
    return _ENV.get(chave) or padrao


PERFIL_CHROME = env("PERFIL_CHROME", r"C:\Automacao\ChromeProfile")
URL_HUBCX = env("URL_HUBCX", "https://hubcx.exemplo.com").rstrip("/")
URL_CRM = env("URL_CRM", "https://crm.exemplo.com").rstrip("/")

# Tamanho da tela do Chrome invisível (sem isso menus podem ficar escondidos).
TAMANHO_JANELA_INVISIVEL = "1920,1080"

# Sites abertos no botão "Fazer login".
URLS_LOGIN = [URL_HUBCX, URL_CRM]
