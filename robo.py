"""
Robô das automações: roda escondido, separado do painel.

- É o ÚNICO processo que abre o Chrome (perfil PERFIL_CHROME do .env).
- Faz a atribuição automática a cada N segundos enquanto estiver ligada no painel,
  sem depender de nenhuma aba do painel estar aberta.
- Executa os cadastros de taxas pedidos pelo painel.
- Grava o que está fazendo em dados/status.json para o painel mostrar.

Sempre inicia com a atribuição DESLIGADA: só começa quando você liga no painel.

Rode com:  python robo.py   (o iniciar_automacao.ps1 já faz isso escondido)
"""

import os
import sys
import time
import traceback

from core import armazenamento as arm
from core.navegador import Navegador

from automacoes.atribuicao_cardapios.automatico import estado_inicial, rodar_ciclo
from automacoes.taxas_entrega.execucao import executar_cadastro

INTERVALO_LACO = 1.0        # de quanto em quanto tempo lê comandos/controle
FECHAR_CHROME_OCIOSO = 120  # desligado há 2 min e sem tarefas: fecha o Chrome


# ---------------------------------------------------------
# Instância única
# ---------------------------------------------------------

def _pid_vivo(pid):
    """O PID é mesmo de um robô? (Confere a linha de comando: depois de reiniciar o
    Windows, o mesmo número pode ser de outro programa, até do próprio painel.)"""
    if not pid:
        return False
    import subprocess
    saida = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"(Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}').CommandLine"],
        capture_output=True, text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).stdout
    return "robo.py" in saida


def pegar_trava():
    arm.garantir_pastas()
    try:
        pid = int(arm.ARQ_TRAVA.read_text().strip())
    except (FileNotFoundError, ValueError):
        pid = 0
    if pid and pid != os.getpid() and _pid_vivo(pid):
        print(f"Já existe um robô rodando (PID {pid}). Saindo.")
        sys.exit(0)
    arm.ARQ_TRAVA.write_text(str(os.getpid()))


def soltar_trava():
    try:
        if arm.ARQ_TRAVA.read_text().strip() == str(os.getpid()):
            arm.ARQ_TRAVA.unlink()
    except OSError:
        pass


# ---------------------------------------------------------
# Robô
# ---------------------------------------------------------

class Robo:
    def __init__(self):
        self.navegador = Navegador()
        self.atribuicao = estado_inicial()
        self.ultimo_ciclo = 0.0
        self.ocioso_desde = time.monotonic()
        self.tarefa = None  # texto do que está fazendo agora (para o painel)
        self.ultima_aparada = 0.0

    # --- status -------------------------------------------------------------

    def gravar_status(self):
        controle = arm.ler_controle()
        arm.gravar_json(arm.ARQ_STATUS, {
            "robo": {
                "pid": os.getpid(),
                "batimento": time.time(),
                "chrome": self.navegador.descricao(),
                "modo_login": self.navegador.modo_login,
                "tarefa": self.tarefa,
            },
            "atribuicao": {**self.atribuicao, "ativa": controle["atribuicao"]["ativa"]},
        })

    # --- comandos -----------------------------------------------------------

    def tratar_comandos(self):
        verificar_agora = False
        for comando in arm.pegar_comandos():
            nome = comando.get("comando")
            if nome == "verificar_agora":
                verificar_agora = True
            elif nome == "fazer_login":
                self._executar("Abrindo Chrome para login", self.navegador.iniciar_login)
            elif nome == "login_feito":
                self.navegador.concluir_login()
                self.atribuicao["login_necessario"] = False
                verificar_agora = True
            elif nome == "fechar_chrome":
                self.navegador.encerrar()
        return verificar_agora

    def _executar(self, tarefa, funcao, *args):
        self.tarefa = tarefa
        self.gravar_status()
        try:
            return funcao(*args)
        except Exception as erro:
            arm.registrar_log(f"Falha em '{tarefa}': {erro}", "erro")
        finally:
            self.tarefa = None

    # --- taxas --------------------------------------------------------------

    def tratar_pedidos_taxas(self):
        for pedido in arm.pedidos_taxas_pendentes():
            self.ocioso_desde = time.monotonic()
            pedido.update(estado="andamento", mensagem="Abrindo o gestor...")
            arm.gravar_pedido_taxas(pedido)

            def progresso(feitas, total, pedido=pedido):
                pedido.update(feitas=feitas, mensagem=f"{feitas} de {total} faixa(s) cadastrada(s)")
                arm.gravar_pedido_taxas(pedido)
                self.gravar_status()

            self.tarefa = f"Cadastrando taxas do cliente {pedido['id_cliente']}"
            self.gravar_status()
            try:
                driver = self.navegador.obter()
                quantidade, mensagem = executar_cadastro(
                    driver, pedido["id_cliente"], pedido["taxas"],
                    log=arm.registrar_log, progresso=progresso,
                )
                pedido.update(
                    estado="concluido" if quantidade == pedido["total"] else "erro",
                    feitas=quantidade, mensagem=mensagem,
                )
                arm.registrar_historico(
                    f"Taxas de entrega (cliente {pedido['id_cliente']})", mensagem, quantidade)
            except Exception as erro:
                texto = " ".join(str(getattr(erro, "msg", None) or erro).split("Stacktrace:")[0].split())
                if self.navegador.driver is not None:
                    from core.navegador import pagina_de_login
                    if pagina_de_login(self.navegador.driver):
                        texto = "Login necessário: clique em Fazer login no menu lateral e tente de novo."
                pedido.update(estado="erro", mensagem=texto[:400])
                arm.registrar_log(f"Erro no cadastro de taxas: {texto[:400]}", "erro")
            finally:
                self.tarefa = None
            arm.gravar_pedido_taxas(pedido)

    # --- atribuição ---------------------------------------------------------

    def tratar_atribuicao(self, verificar_agora):
        controle = arm.ler_controle()
        cfg = controle["atribuicao"]
        self.navegador.definir_invisivel(controle.get("chrome_invisivel", True))

        if self.navegador.modo_login:
            return  # pausada enquanto o login está aberto
        if not cfg["ativa"]:
            return

        self.ocioso_desde = time.monotonic()
        intervalo = max(5, int(cfg.get("intervalo", 10)))
        if not verificar_agora and time.monotonic() - self.ultimo_ciclo < intervalo:
            return

        self.ultimo_ciclo = time.monotonic()
        self.tarefa = "Verificando a Esteira"
        self.gravar_status()
        try:
            rodar_ciclo(self.navegador, int(cfg.get("capacidade", 7)), self.atribuicao)
        finally:
            self.tarefa = None
            # Conta o intervalo a partir do FIM do ciclo.
            self.ultimo_ciclo = time.monotonic()

    # --- laço ---------------------------------------------------------------

    def fechar_chrome_se_ocioso(self):
        if (self.navegador.aberto and not self.navegador.modo_login
                and time.monotonic() - self.ocioso_desde > FECHAR_CHROME_OCIOSO):
            arm.registrar_log("Atribuição desligada: Chrome fechado para economizar memória.")
            self.navegador.encerrar(registrar=False)

    def manutencao(self):
        if time.monotonic() - self.ultima_aparada > 600:
            arm.aparar_arquivos()
            arm.limpar_pedidos_antigos()
            self.ultima_aparada = time.monotonic()

    def rodar(self):
        # Sempre começa desligada (capacidade e intervalo continuam salvos).
        arm.alterar_controle("atribuicao.ativa", False)
        arm.pegar_comandos()  # descarta comandos que sobraram de antes
        arm.registrar_log("Robô iniciado (atribuição desligada).")
        estava_ativa = False

        while True:
            try:
                verificar_agora = self.tratar_comandos()
                ativa = arm.ler_controle()["atribuicao"]["ativa"]
                if ativa != estava_ativa:
                    arm.registrar_log(f"Atribuição automática {'ligada' if ativa else 'desligada'}.")
                    estava_ativa = ativa
                    verificar_agora = verificar_agora or ativa  # ao ligar, verifica na hora
                self.tratar_pedidos_taxas()
                self.tratar_atribuicao(verificar_agora)
                self.fechar_chrome_se_ocioso()
                self.manutencao()
                self.gravar_status()
            except Exception as erro:
                arm.registrar_log(f"Erro inesperado no robô: {erro}", "erro")
                traceback.print_exc()
                time.sleep(5)
            time.sleep(INTERVALO_LACO)


def main():
    pegar_trava()
    robo = Robo()
    try:
        robo.rodar()
    except KeyboardInterrupt:
        pass
    except Exception as erro:
        # Robô escondido não tem tela: deixa o motivo no log para o painel mostrar.
        arm.registrar_log(f"Robô parou por erro: {erro}", "erro")
        with open(arm.PASTA / "robo_erro.log", "a", encoding="utf-8") as arquivo:
            arquivo.write(traceback.format_exc() + "\n")
        raise
    finally:
        robo.navegador.encerrar(registrar=False)
        arm.registrar_log("Robô encerrado.")
        soltar_trava()


def iniciar_em_segundo_plano():
    """Sobe o robô escondido e solto do processo que chamou (usado pelo painel)."""
    import subprocess
    pasta = os.path.dirname(os.path.abspath(__file__))
    arm.garantir_pastas()
    saida = open(arm.PASTA / "robo_saida.log", "a", encoding="utf-8")
    subprocess.Popen(
        [sys.executable, os.path.join(pasta, "robo.py")],
        cwd=pasta, stdout=saida, stderr=saida, stdin=subprocess.DEVNULL,
        creationflags=(getattr(subprocess, "CREATE_NO_WINDOW", 0)
                       | getattr(subprocess, "DETACHED_PROCESS", 0)
                       | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)),
        close_fds=True,
    )


if __name__ == "__main__":
    main()
