"""Notificação do Windows (aquele aviso no canto da tela), sem instalar nada."""

import subprocess
from xml.sax.saxutils import escape

# Usa o identificador do PowerShell, que o Windows já reconhece para notificações.
_APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"

_SCRIPT = r"""
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml(@'
<toast><visual><binding template="ToastGeneric"><text>{titulo}</text><text>{mensagem}</text></binding></visual></toast>
'@)
$toast = New-Object Windows.UI.Notifications.ToastNotification $xml
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{app_id}').Show($toast)
"""


def notificar_windows(titulo, mensagem):
    """Mostra a notificação sem travar a automação (roda em segundo plano)."""
    script = _SCRIPT.format(titulo=escape(titulo), mensagem=escape(mensagem), app_id=_APP_ID)
    try:
        subprocess.Popen(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        pass  # Notificação é só um extra; nunca deve quebrar a automação.
