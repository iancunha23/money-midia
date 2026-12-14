# Instalador do Money Mídia para Windows: Python, FFmpeg, Pillow e atalho da API.
# Rode com dois cliques em instalar.bat (não precisa abrir este arquivo).
$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Raiz

function Passo($t)  { Write-Host "`n==> $t" -ForegroundColor Cyan }
function Ok($t)     { Write-Host "    OK  $t" -ForegroundColor Green }
function Aviso($t)  { Write-Host "    !!  $t" -ForegroundColor Yellow }

function Atualizar-Path {
    $m = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $u = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$m;$u"
}

function Tem($cmd) { [bool](Get-Command $cmd -CommandType Application -ErrorAction SilentlyContinue) }

# Nome diferente de "py" de proposito: no PowerShell uma funcao "Py" esconderia o programa py.exe
function Rodar-Python { & $script:PyExe @script:PyArgs @args }

function Achar-Python {
    if (Tem "py") { return @("py", "-3") }
    foreach ($c in @("python", "python3")) {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        # Ignora o atalho falso da Microsoft Store (WindowsApps), que não é o Python de verdade
        if ($cmd -and $cmd.Source -notlike "*WindowsApps*") { return @($c) }
    }
    # sem retorno = nao achou (o chamador recebe uma lista vazia)
}

function Winget-Instalar($id, $nome) {
    if (-not (Tem "winget")) {
        throw "O 'winget' nao existe neste Windows. Atualize o 'Instalador de Aplicativo' pela Microsoft Store e rode de novo."
    }
    Write-Host "    Instalando $nome (pode demorar alguns minutos)..."
    winget install -e --id $id --accept-package-agreements --accept-source-agreements --silent
    if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne -1978335189) {  # -1978335189 = ja instalado
        throw "Falha ao instalar $nome (codigo $LASTEXITCODE)."
    }
    Atualizar-Path
}

Write-Host "Instalador Money Midia" -ForegroundColor White

# 1. Python
Passo "Python 3"
$py = @(Achar-Python)
if ($py.Count -eq 0) {
    Winget-Instalar "Python.Python.3.12" "Python 3.12"
    $py = @(Achar-Python)
    if ($py.Count -eq 0) { throw "Python instalado, mas o Windows ainda nao o encontra. Feche esta janela e rode instalar.bat de novo." }
}
$script:PyExe = (Get-Command $py[0] -CommandType Application | Select-Object -First 1).Source
$script:PyArgs = @($py | Select-Object -Skip 1)
$versao = Rodar-Python --version
Ok "$versao"

# 2. FFmpeg
Passo "FFmpeg"
if (-not (Tem "ffmpeg")) {
    Winget-Instalar "Gyan.FFmpeg" "FFmpeg"
}
if (Tem "ffmpeg") {
    Ok ((ffmpeg -hide_banner -version | Select-Object -First 1) -replace "Copyright.*", "")
} else {
    Aviso "FFmpeg instalado, mas so vai aparecer depois de fechar e abrir esta janela. Rode instalar.bat de novo para conferir."
}

# 3. Pillow
Passo "Pillow (edicao de fotos)"
Rodar-Python -m pip install --upgrade --quiet pip
Rodar-Python -m pip install --quiet -r (Join-Path $Raiz "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar o Pillow." }
Ok "Pillow instalado"

# 4. Verificacao geral
Passo "Verificando tudo"
Rodar-Python (Join-Path $Raiz ".claude\skills\editor-midia\scripts\detectar_ambiente.py")

# 5. Atalho na Area de Trabalho
Passo "Atalho 'API Money Midia' na Area de Trabalho"
$desk = [Environment]::GetFolderPath("Desktop")
$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut((Join-Path $desk "API Money Midia.lnk"))
$lnk.TargetPath = Join-Path $Raiz "iniciar-api.bat"
$lnk.WorkingDirectory = $Raiz
$lnk.Save()
Ok "Atalho criado"

# 6. Ligar a API agora
Passo "Ligando a API"
Start-Process -FilePath (Join-Path $Raiz "iniciar-api.bat") -WorkingDirectory $Raiz
Start-Sleep -Seconds 3
try {
    $s = Invoke-RestMethod "http://127.0.0.1:8765/saude" -TimeoutSec 5
    Ok "API respondendo em http://127.0.0.1:8765 (pasta: $($s.pasta))"
} catch {
    Aviso "A API ainda nao respondeu. Veja a janela preta 'API Money Midia' que abriu."
}

Write-Host "`nPronto! Proximo passo: carregar o painel no Premiere (veja api\LEIA-ME.md, parte 3)." -ForegroundColor Green
