# Se ejecuta en GitHub, nunca en un equipo con la app de verdad: instala, abre y desinstala Maqueta.
param([string]$Instalador, [string]$Desde)
$ErrorActionPreference = 'Stop'
if (-not $env:GITHUB_ACTIONS) { throw 'Solo para GitHub: aquí sustituiría la app instalada.' }
$exe = "$env:LOCALAPPDATA\Programs\maqueta\Maqueta.exe"; $nueva = (Get-Content "$PSScriptRoot\version.txt").Trim()
function Version { if (Test-Path $exe) { (Get-Item $exe).VersionInfo.ProductVersion -replace '^(\d+\.\d+\.\d+).*', '$1' } }
function Instalar($f) { Get-Process Maqueta -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Process -Wait (Resolve-Path $f) -ArgumentList '/S'; for ($i = 0; $i -lt 60 -and -not (Test-Path $exe); $i++) { Start-Sleep 1 } }
function Abrir { Start-Process $exe; for ($i = 0; $i -lt 60; $i++) { $p = Get-Process Maqueta -ErrorAction SilentlyContinue | Where-Object MainWindowHandle | Select-Object -First 1; if ($p) { return $p }; Start-Sleep 1 }; throw 'No se abre ninguna ventana' }
if ($Instalador) {
  Instalar $Instalador; if ((Version) -ne $nueva) { throw "Instalada $(Version), esperaba $nueva" }
  $p = Abrir; Start-Sleep 8; $p.Refresh(); if ($p.HasExited) { throw 'Se ha cerrado sola' }; if ($p.MainWindowTitle -notmatch 'Maqueta') { throw "Título: $($p.MainWindowTitle)" }
  $web = Invoke-WebRequest 'http://localhost:4180/' -UseBasicParsing; if ($web.Content -notmatch '<title>Maqueta') { throw 'La ventana no sirve la app' }
  "Arranca la $nueva"; $null = $p.CloseMainWindow(); Start-Sleep 5; exit 0
}
# La penúltima versión que ya sabe actualizarse: se instala, se deja que baje la nueva y se cierra.
$antes = gh release list --json tagName --jq '.[].tagName' | Where-Object { $_ -match '^v\d+\.\d+\.\d+$' -and $_ -ne 'v1.0.0' -and $_ -ne "v$nueva" } | Sort-Object { [version]$_.Substring(1) } -Descending | Select-Object -First 1
if (-not $antes) { 'Es la primera que se actualiza sola: no hay ninguna anterior con la que probar.'; exit 0 }
New-Item -ItemType Directory -Force antes | Out-Null; gh release download $antes --pattern Maqueta-Windows.exe --dir antes; Instalar antes/Maqueta-Windows.exe; "Instalada $(Version)"
# GitHub tarda un poco en decir a todo el mundo cuál es la última, y la app solo mira al abrirse y cada cuatro horas: se espera a que lo diga y, si aun así no baja, se vuelve a abrir.
$feed = "https://github.com/$env:GH_REPO/releases"; for ($i = 0; $i -lt 30; $i++) { try { $web = Invoke-RestMethod "$feed/latest" -Headers @{ Accept = 'application/json' }; if ($web.tag_name -eq "v$nueva" -and (Invoke-WebRequest "$feed.atom" -UseBasicParsing).Content -match "/v$([regex]::Escape($nueva))\b") { break } } catch { }; Start-Sleep 5 }; "GitHub anuncia la $($web.tag_name)"
$bajada = "$env:LOCALAPPDATA\maqueta-updater\pending\update-info.json"; for ($n = 0; $n -lt 4 -and -not (Test-Path $bajada); $n++) { if ($n) { "Intento $($n + 1)"; Get-Process Maqueta -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 3 }; $p = Abrir; for ($i = 0; $i -lt 90 -and -not (Test-Path $bajada); $i++) { Start-Sleep 1 } }; if (-not (Test-Path $bajada)) { throw 'No ha bajado la versión nueva' }
Start-Sleep 5; $null = $p.CloseMainWindow(); for ($i = 0; $i -lt 120 -and (Version) -ne $nueva; $i++) { Start-Sleep 1 }
if ((Version) -ne $nueva) { throw "Al cerrar sigue la $(Version)" }; "De $antes a v$nueva sola, al cerrar"; exit 0
