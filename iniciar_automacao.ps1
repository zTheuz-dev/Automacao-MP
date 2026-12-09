# Abre o painel (Streamlit) e o robô (robo.py), escondidos, se estiver entre 10:00 e 17:10.
# Cada um só é aberto se ainda não estiver rodando.
$agora = (Get-Date).TimeOfDay
if ($agora -lt [TimeSpan]'10:00' -or $agora -ge [TimeSpan]'17:10') { exit }

Set-Location $PSScriptRoot

# Robô: a trava dados\robo.lock guarda o PID; o próprio robo.py também recusa uma 2ª cópia.
$roboRodando = $false
$trava = Join-Path $PSScriptRoot 'dados\robo.lock'
if (Test-Path $trava) {
    $pidRobo = (Get-Content $trava -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($pidRobo -and (Get-Process -Id $pidRobo -ErrorAction SilentlyContinue)) { $roboRodando = $true }
}
if (-not $roboRodando) {
    New-Item -ItemType Directory -Force (Join-Path $PSScriptRoot 'dados') | Out-Null
    # Saída do robô vai para arquivo: se ele cair logo ao iniciar, o motivo fica registrado.
    Start-Process python -ArgumentList 'robo.py' -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $PSScriptRoot 'dados\robo_saida.log') `
        -RedirectStandardError (Join-Path $PSScriptRoot 'dados\robo_erros.log')
}

# Painel
$painelAberto = Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue
if (-not $painelAberto) {
    Start-Process python -ArgumentList '-m', 'streamlit', 'run', 'app.py', '--server.port', '8501' -WindowStyle Hidden
}
