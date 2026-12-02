"""
Controle do Chrome (Selenium). Usado SOMENTE pelo robô (robo.py), que é o
único dono do Chrome. O painel nunca abre Chrome: ele manda comandos.

- Chrome invisível (headless) por padrão; a opção fica no menu lateral do painel.
- "Fazer login": abre o Chrome VISÍVEL no HubCX e no CRM.
  Depois de "Login feito", volta a abrir invisível já logado
  (o login fica salvo no perfil PERFIL_CHROME).
"""

import subprocess
import time

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By

from core.armazenamento import registrar_log
from core.config import PERFIL_CHROME, TAMANHO_JANELA_INVISIVEL, URLS_LOGIN


def fechar_chrome_do_perfil():
    """
    Fecha Chromes que ficaram abertos usando PERFIL_CHROME. Sem isso, um Chrome
    esquecido trava o perfil e o novo falha com "DevToolsActivePort file doesn't exist".
    """
    perfil = PERFIL_CHROME.replace("'", "''")
    comando = (
        "Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | "
        f"Where-Object {{ $_.CommandLine -like '*{perfil}*' }} | "
        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", comando],
        capture_output=True, timeout=30,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _abrir_chrome(invisivel):
    options = Options()
    options.add_argument(f"--user-data-dir={PERFIL_CHROME}")
    if invisivel:
        options.add_argument("--headless=new")
        options.add_argument(f"--window-size={TAMANHO_JANELA_INVISIVEL}")
    else:
        options.add_argument("--start-maximized")
    return webdriver.Chrome(service=Service(), options=options)


class Navegador:
    """Um único Chrome, aberto sob demanda e reaberto se travar ou mudar de modo."""

    def __init__(self):
        self.driver = None
        self.invisivel_atual = None
        self.modo_login = False
        self.invisivel_preferido = True

    # --- estado -------------------------------------------------------------

    @property
    def aberto(self):
        return self.driver is not None

    def descricao(self):
        if not self.aberto:
            return "fechado"
        return "invisível" if self.invisivel_atual else "visível"

    def _modo_desejado(self):
        return self.invisivel_preferido and not self.modo_login

    # --- abrir/fechar -------------------------------------------------------

    def obter(self):
        """Retorna o Chrome aberto (no modo certo) ou abre um novo."""
        invisivel = self._modo_desejado()

        if self.driver is not None:
            if self.invisivel_atual != invisivel:
                self.encerrar()
            else:
                try:
                    _ = self.driver.current_url
                    return self.driver
                except WebDriverException:
                    self.encerrar()

        try:
            self.driver = _abrir_chrome(invisivel)
        except WebDriverException as erro:
            if "session not created" not in str(erro).lower():
                raise
            registrar_log("Chrome não abriu (perfil preso). Fechando Chrome antigo e tentando de novo.")
            fechar_chrome_do_perfil()
            time.sleep(1)
            self.driver = _abrir_chrome(invisivel)

        self.invisivel_atual = invisivel
        registrar_log(f"Chrome aberto ({'invisível' if invisivel else 'visível'}).")
        return self.driver

    def encerrar(self, registrar=True):
        if self.driver is not None:
            try:
                self.driver.quit()
            except Exception:
                pass
            if registrar:
                registrar_log("Chrome fechado.")
        self.driver = None
        self.invisivel_atual = None

    def garantir_site(self, url_base):
        driver = self.obter()
        if not driver.current_url.startswith(url_base):
            driver.get(url_base)
        return driver

    def definir_invisivel(self, invisivel):
        """Muda a preferência; o Chrome atual é reaberto no próximo uso se o modo mudou."""
        self.invisivel_preferido = bool(invisivel)

    # --- login --------------------------------------------------------------

    def iniciar_login(self):
        """Fecha o Chrome atual e abre um VISÍVEL com HubCX e CRM em abas."""
        self.encerrar(registrar=False)
        self.modo_login = True
        driver = self.obter()
        driver.get(URLS_LOGIN[0])
        for url in URLS_LOGIN[1:]:
            driver.switch_to.new_window("tab")
            driver.get(url)
        registrar_log("Chrome aberto para login. Faça o login e clique em Login feito.")

    def concluir_login(self):
        self.encerrar(registrar=False)
        self.modo_login = False
        registrar_log("Login concluído; o Chrome volta a abrir no modo configurado.")


# ---------------------------------------------------------
# Ajudas de página (HubCX)
# ---------------------------------------------------------

# Textos de botões que fecham pop-ups (comparados sem acento/maiúsculas).
_TEXTOS_FECHAR = ("fechar", "ok", "entendi", "agora nao", "depois", "lembrar depois", "cancelar", "x", "×")

_JS_FECHAR_POPUPS = """
const textos = arguments[0];
const norm = s => (s || '').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').trim().toLowerCase();
const fechados = [];
for (const d of document.querySelectorAll('[role="dialog"][aria-modal="true"], [role="alertdialog"]')) {
  const nome = d.getAttribute('aria-label') || 'pop-up';
  const botoes = [...d.querySelectorAll('button, [role="button"]')];
  const botao = botoes.find(b => textos.includes(norm(b.innerText)) ||
                                 textos.includes(norm(b.getAttribute('aria-label'))));
  if (botao) { botao.click(); } else { d.remove(); }
  fechados.push(nome);
}
return fechados;
"""

XPATH_ALERTA_HORARIO = '//*[@id="root"]/div/div[1]/main/div[2]/div'
XPATH_FECHAR_ALERTA_HORARIO = f"{XPATH_ALERTA_HORARIO}/div[1]/div/button"

XPATH_AVISO_NOVA_VERSAO = '//*[@id="root"]/div/div[1]'
XPATH_BOTAO_NOVA_VERSAO = '//*[@id="root"]/div/div[1]/button[1]'


def _fechar_alerta_horario(driver):
    """Alerta do HubCX que aparece às 10:00, 12:00, 13:00 e 17:00: se existir, fecha."""
    try:
        botoes = driver.find_elements(By.XPATH, XPATH_FECHAR_ALERTA_HORARIO)
        if not botoes:
            return False
        botoes[0].click()
    except WebDriverException:
        return False
    registrar_log("Alerta de horário do HubCX fechado.")
    return True


def fechar_popups(driver):
    """
    Fecha pop-ups que ficam por cima da tela (alerta de horário, "Lembrete de ponto"...).
    Clica no botão de fechar; se não achar, remove o pop-up da tela.
    """
    if _fechar_alerta_horario(driver):
        time.sleep(0.5)
    try:
        fechados = driver.execute_script(_JS_FECHAR_POPUPS, list(_TEXTOS_FECHAR)) or []
    except WebDriverException:
        return []
    for nome in fechados:
        registrar_log(f"Pop-up fechado: {nome}.")
    return fechados


def atualizar_se_nova_versao(driver):
    """Se o HubCX mostrar o aviso de nova versão, clica em atualizar e espera carregar."""
    try:
        avisos = driver.find_elements(By.XPATH, XPATH_AVISO_NOVA_VERSAO)
        botoes = driver.find_elements(By.XPATH, XPATH_BOTAO_NOVA_VERSAO)
        if not avisos or not botoes:
            return False
        # Confere o texto para não confundir com outra div da página.
        texto = (avisos[0].text or "").lower()
        if "vers" not in texto and "atualiz" not in texto:
            return False
        try:
            botoes[0].click()
        except WebDriverException:
            driver.refresh()
    except WebDriverException:
        return False

    time.sleep(4)
    registrar_log("HubCX tinha uma nova versão; página atualizada.")
    return True


_JS_TELA_LOGIN = """
const t = (document.querySelector('#root main') || document.body).innerText || '';
const n = t.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase();
return n.includes('entrar no hub cx') || n.includes('acesso com a conta google')
    || n.includes('entrar com e-mail');
"""


def pagina_de_login(driver):
    """
    A tela atual é de login? O HubCX mostra "Entrar no Hub CX" SEM mudar o
    endereço (continua em /esteira), então também confere o texto da página.
    """
    try:
        url = driver.current_url.lower()
    except Exception:
        return False
    if any(p in url for p in ("login", "signin", "auth", "entrar", "accounts.google")):
        return True
    try:
        return bool(driver.execute_script(_JS_TELA_LOGIN))
    except Exception:
        return False
