param(
    [int]$PlatformPort = 19180,
    [int]$BattlePort = 19200,
    [string]$Secret = "tg-dev-shared-secret-change-in-prod"
)
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$binDir = Join-Path $root ".local\bin"
$dataDir = Join-Path $root ".local\data"
New-Item -ItemType Directory -Force -Path $binDir, $dataDir | Out-Null

$battleBin = Join-Path $binDir "tg-battle-server.exe"
$lobbyBin = Join-Path $binDir "tg-lobby.exe"
$stateFile = Join-Path $dataDir "tg_lobby_state.json"

Write-Output "[1/3] Building standalone battle server..."
Push-Location (Join-Path $root "server-battle")
go build -o $battleBin ./cmd/battle-server
if ($LASTEXITCODE -ne 0) { throw "battle server build failed" }
Pop-Location

Write-Output "[2/3] Building isolated platform lobby server..."
Push-Location (Join-Path $root "server-platform\go\tg_lobby")
go build -o $lobbyBin ./cmd/tg-lobby
if ($LASTEXITCODE -ne 0) { throw "platform lobby build failed" }
Pop-Location

Write-Output "[3/3] Starting battle (:$BattlePort) and platform lobby (:$PlatformPort, state=$stateFile)..."
$env:TG_ENV = "dev"
$env:TG_SHARED_SECRET = $Secret
$env:TG_STATE_FILE = $stateFile
$env:TG_BATTLE_ADDR = ":$BattlePort"
$env:TG_LOBBY_ADDR = ":$PlatformPort"
$env:TG_BATTLE_HTTP_URL = "http://127.0.0.1:$BattlePort"
$env:TG_BATTLE_WS_URL = "ws://127.0.0.1:$BattlePort"
$env:TG_LOBBY_PUBLIC_URL = "http://127.0.0.1:$PlatformPort"

$pBattle = Start-Process -FilePath $battleBin -PassThru -NoNewWindow
$pLobby = Start-Process -FilePath $lobbyBin -PassThru -NoNewWindow

Write-Output "Running! Battle PID=$($pBattle.Id) on :$BattlePort | Platform Lobby PID=$($pLobby.Id) on :$PlatformPort"
Write-Output "Press Ctrl+C to stop both services."
try {
    Wait-Process -Id $pBattle.Id, $pLobby.Id
} finally {
    if (-not $pBattle.HasExited) { Stop-Process -Id $pBattle.Id -Force -ErrorAction SilentlyContinue }
    if (-not $pLobby.HasExited) { Stop-Process -Id $pLobby.Id -Force -ErrorAction SilentlyContinue }
}
