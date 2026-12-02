"""
Arquivos em dados/ que ligam o painel (Streamlit) ao robô (robo.py).

- controle.json   -> configurações que o painel grava e o robô lê
                     (ligado/desligado, capacidade, intervalo, Chrome invisível).
- comandos/*.json -> pedidos pontuais do painel (verificar agora, fazer login...).
                     O robô executa e apaga. Um arquivo por comando evita que um
                     processo sobrescreva o que o outro acabou de gravar.
- status.json     -> o que o robô está fazendo (só o robô grava).
- pedidos_taxas/  -> cadastros de taxas pedidos pelo painel e feitos pelo robô.
- logs.jsonl / historico.jsonl -> uma linha JSON por registro.

Nada aqui depende do Streamlit: o robô usa o mesmo módulo.
"""

import json
import os
import time
import uuid
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "dados"
ARQ_CONTROLE = PASTA / "controle.json"
ARQ_STATUS = PASTA / "status.json"
ARQ_LOGS = PASTA / "logs.jsonl"
ARQ_HISTORICO = PASTA / "historico.jsonl"
ARQ_TRAVA = PASTA / "robo.lock"
PASTA_COMANDOS = PASTA / "comandos"
PASTA_PEDIDOS_TAXAS = PASTA / "pedidos_taxas"

LIMITE_LOGS = 500
LIMITE_HISTORICO = 1000

CONTROLE_PADRAO = {
    "atribuicao": {"ativa": False, "capacidade": 7, "intervalo": 10},
    "chrome_invisivel": True,
}


def garantir_pastas():
    for pasta in (PASTA, PASTA_COMANDOS, PASTA_PEDIDOS_TAXAS):
        pasta.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# JSON
# ---------------------------------------------------------

def ler_json(caminho, padrao=None):
    """Lê um JSON; se não existir ou estiver no meio de uma gravação, devolve o padrão."""
    for _ in range(3):
        try:
            with open(caminho, encoding="utf-8") as arquivo:
                return json.load(arquivo)
        except FileNotFoundError:
            break
        except (json.JSONDecodeError, PermissionError, OSError):
            time.sleep(0.05)
    return json.loads(json.dumps(padrao)) if padrao is not None else None


def gravar_json(caminho, dados):
    """Grava num arquivo temporário e troca de uma vez (quem lê nunca vê meio arquivo)."""
    garantir_pastas()
    temporario = Path(f"{caminho}.{os.getpid()}.tmp")
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=1)
    for _ in range(20):
        try:
            os.replace(temporario, caminho)
            return
        except PermissionError:
            # No Windows, o destino pode estar aberto para leitura neste instante.
            time.sleep(0.05)
    os.replace(temporario, caminho)


# ---------------------------------------------------------
# Controle (painel grava, robô lê)
# ---------------------------------------------------------

def _mesclar(padrao, atual):
    resultado = dict(padrao)
    for chave, valor in (atual or {}).items():
        if isinstance(valor, dict) and isinstance(padrao.get(chave), dict):
            resultado[chave] = _mesclar(padrao[chave], valor)
        else:
            resultado[chave] = valor
    return resultado


def ler_controle():
    return _mesclar(CONTROLE_PADRAO, ler_json(ARQ_CONTROLE, {}))


def alterar_controle(caminho_chave, valor):
    """Ex.: alterar_controle("atribuicao.ativa", True)."""
    controle = ler_controle()
    alvo = controle
    partes = caminho_chave.split(".")
    for parte in partes[:-1]:
        alvo = alvo.setdefault(parte, {})
    alvo[partes[-1]] = valor
    gravar_json(ARQ_CONTROLE, controle)
    return controle


# ---------------------------------------------------------
# Comandos (painel cria, robô executa e apaga)
# ---------------------------------------------------------

def enviar_comando(nome, **dados):
    garantir_pastas()
    arquivo = PASTA_COMANDOS / f"{time.time():.6f}_{uuid.uuid4().hex[:6]}.json"
    gravar_json(arquivo, {"comando": nome, **dados})


def pegar_comandos():
    """Devolve os comandos pendentes em ordem de chegada e já os apaga."""
    garantir_pastas()
    comandos = []
    for arquivo in sorted(PASTA_COMANDOS.glob("*.json")):
        dados = ler_json(arquivo)
        try:
            arquivo.unlink()
        except OSError:
            continue
        if dados:
            comandos.append(dados)
    return comandos


# ---------------------------------------------------------
# Status (robô grava, painel lê)
# ---------------------------------------------------------

def ler_status():
    return ler_json(ARQ_STATUS, {}) or {}


def robo_rodando(tolerancia=15):
    """O robô grava um 'batimento' a cada segundo; sem batimento recente, está parado."""
    batimento = ler_status().get("robo", {}).get("batimento", 0)
    return time.time() - batimento < tolerancia


# ---------------------------------------------------------
# Logs e histórico
# ---------------------------------------------------------

def _anexar(caminho, registro):
    garantir_pastas()
    with open(caminho, "a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")


def _ler_linhas(caminho, limite):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            linhas = arquivo.readlines()
    except FileNotFoundError:
        return []
    registros = []
    for linha in reversed(linhas[-limite:]):  # mais recente primeiro
        try:
            registros.append(json.loads(linha))
        except json.JSONDecodeError:
            continue
    return registros


def _aparar(caminho, limite):
    """Mantém só as últimas `limite` linhas (chamado pelo robô de vez em quando)."""
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            linhas = arquivo.readlines()
        if len(linhas) > limite * 1.2:
            temporario = Path(f"{caminho}.tmp")
            temporario.write_text("".join(linhas[-limite:]), encoding="utf-8")
            os.replace(temporario, caminho)
    except (FileNotFoundError, PermissionError, OSError):
        pass


def registrar_log(mensagem, tipo="info"):
    _anexar(ARQ_LOGS, {
        "Horário": datetime.now().strftime("%d/%m %H:%M:%S"),
        "Tipo": tipo.upper(),
        "Mensagem": mensagem,
    })


def registrar_historico(acao, resultado, quantidade=0):
    _anexar(ARQ_HISTORICO, {
        "Data": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "Ação": acao,
        "Resultado": resultado,
        "Quantidade": quantidade,
    })


def ler_logs(limite=300):
    return _ler_linhas(ARQ_LOGS, limite)


def ler_historico(limite=300):
    return _ler_linhas(ARQ_HISTORICO, limite)


def aparar_arquivos():
    _aparar(ARQ_LOGS, LIMITE_LOGS)
    _aparar(ARQ_HISTORICO, LIMITE_HISTORICO)


# ---------------------------------------------------------
# Pedidos de taxas (painel cria, robô executa)
# ---------------------------------------------------------

def criar_pedido_taxas(id_cliente, taxas):
    garantir_pastas()
    pedido_id = f"{int(time.time() * 1000)}_{id_cliente}"
    gravar_json(PASTA_PEDIDOS_TAXAS / f"{pedido_id}.json", {
        "id": pedido_id,
        "id_cliente": id_cliente,
        "taxas": taxas,
        "estado": "pendente",  # pendente -> andamento -> concluido | erro
        "feitas": 0,
        "total": len(taxas),
        "mensagem": "Aguardando o robô.",
        "criado": time.time(),
    })
    return pedido_id


def ler_pedido_taxas(pedido_id):
    return ler_json(PASTA_PEDIDOS_TAXAS / f"{pedido_id}.json")


def gravar_pedido_taxas(pedido):
    gravar_json(PASTA_PEDIDOS_TAXAS / f"{pedido['id']}.json", pedido)


def pedidos_taxas_pendentes():
    garantir_pastas()
    pedidos = [ler_json(arquivo) for arquivo in sorted(PASTA_PEDIDOS_TAXAS.glob("*.json"))]
    return [p for p in pedidos if p and p.get("estado") == "pendente"]


def limpar_pedidos_antigos(horas=24):
    limite = time.time() - horas * 3600
    for arquivo in PASTA_PEDIDOS_TAXAS.glob("*.json"):
        pedido = ler_json(arquivo) or {}
        if pedido.get("estado") in ("concluido", "erro") and pedido.get("criado", 0) < limite:
            try:
                arquivo.unlink()
            except OSError:
                pass
