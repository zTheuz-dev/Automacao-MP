# Fecha o painel, o robô e o Chrome da automação.

# Painel: processo que serve a porta 8501 (e o que ele tiver aberto).
$conexoes = Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue
foreach ($c in $conexoes) {
    taskkill /PID $c.OwningProcess /T /F 2>$null | Out-Null
}

# Robô: PID gravado em dados\robo.lock (/T fecha junto o chromedriver e o Chrome dele).
$trava = Join-Path $PSScriptRoot 'dados\robo.lock'
if (Test-Path $trava) {
    $pidRobo = (Get-Content $trava -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($pidRobo -and (Get-Process -Id $pidRobo -ErrorAction SilentlyContinue)) {
        taskkill /PID $pidRobo /T /F 2>$null | Out-Null
    }
    Remove-Item $trava -Force -ErrorAction SilentlyContinue
}

# Qualquer Chrome que tenha sobrado usando o perfil da automação.
Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" |
    Where-Object { $_.CommandLine -like '*Automacao\ChromeProfile*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
