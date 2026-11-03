
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("on", "off", "status")]
    [string]$Action
)

$BaseUrl = "http://127.0.0.1:8000"
$Origin = "http://127.0.0.1:3000"
$CredentialPath = Join-Path $env:LOCALAPPDATA "MyProject\simulation-credential.xml"

$CredentialDirectory = Split-Path $CredentialPath
New-Item -ItemType Directory -Path $CredentialDirectory -Force | Out-Null

# Получаем сохранённые данные или запрашиваем их при первом запуске
if (Test-Path $CredentialPath) {
    $Credential = Import-Clixml $CredentialPath
}
else {
    $Credential = Get-Credential -Message "Введите данные администратора"
    $Credential | Export-Clixml -Path $CredentialPath
}

$Email = $Credential.UserName
$PlainPassword = $Credential.GetNetworkCredential().Password

$Session = New-Object Microsoft.PowerShell.Commands.WebRequestSession

try {
    $Body = @{
        email = $Email
        password = $PlainPassword
    } | ConvertTo-Json

    # Авторизация
    Invoke-RestMethod "$BaseUrl/auth/login" `
        -Method POST `
        -ContentType "application/json" `
        -Headers @{ Origin = $Origin } `
        -Body $Body `
        -WebSession $Session | Out-Null

    $Endpoint = switch ($Action) {
        "on"     { "/simulation/enable" }
        "off"    { "/simulation/disable" }
        "status" { "/simulation/status" }
    }

    $Method = if ($Action -eq "status") { "GET" } else { "POST" }

    # Выполнение команды
    Invoke-RestMethod "$BaseUrl$Endpoint" `
        -Method $Method `
        -Headers @{ Origin = $Origin } `
        -WebSession $Session
}
finally {
    $PlainPassword = $null
    $Body = $null
}
