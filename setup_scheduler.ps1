# Crypto Trench Researcher - Windows Task Scheduler Setup
# Run this script as Administrator in PowerShell:
#   Right-click PowerShell -> Run as Administrator
#   Then: cd "C:\Users\Public\crypto-agent"
#   Then: .\setup_scheduler.ps1

$taskName = "CryptoTrenchResearcher"
$description = "Runs the Crypto Trench Researcher agent every 30 minutes to scan for alpha and auto-post"
$batchFile = "C:\Users\Public\crypto-agent\run_agent.bat"
$workingDir = "C:\Users\Public\crypto-agent"

# Check if running as admin
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "ERROR: This script must be run as Administrator!" -ForegroundColor Red
    Write-Host "Right-click PowerShell and select 'Run as Administrator'" -ForegroundColor Yellow
    exit 1
}

# Remove existing task if it exists
$existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "Removing existing task '$taskName'..." -ForegroundColor Yellow
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
}

# Create the action (run the batch file)
$action = New-ScheduledTaskAction -Execute $batchFile -WorkingDirectory $workingDir

# Create the trigger (every 30 minutes, indefinitely)
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 30) -RepetitionDuration ([TimeSpan]::MaxValue)

# Create settings
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 25) `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 5)

# Get current user for the task principal
$username = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

# Register the task (runs whether user is logged in or not requires password,
# so we use "run only when user is logged on" which doesn't)
$principal = New-ScheduledTaskPrincipal -UserId $username -LogonType Interactive -RunLevel Highest

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Principal $principal `
    -Description $description

Write-Host ""
Write-Host "SUCCESS! Task '$taskName' has been created." -ForegroundColor Green
Write-Host ""
Write-Host "Schedule: Every 30 minutes" -ForegroundColor Cyan
Write-Host "Action:   $batchFile" -ForegroundColor Cyan
Write-Host "Logs:     $workingDir\logs\scheduler.log" -ForegroundColor Cyan
Write-Host ""
Write-Host "To manage the task:" -ForegroundColor Yellow
Write-Host "  View:    Get-ScheduledTask -TaskName '$taskName'" -ForegroundColor White
Write-Host "  Run now: Start-ScheduledTask -TaskName '$taskName'" -ForegroundColor White
Write-Host "  Stop:    Stop-ScheduledTask -TaskName '$taskName'" -ForegroundColor White
Write-Host "  Disable: Disable-ScheduledTask -TaskName '$taskName'" -ForegroundColor White
Write-Host "  Remove:  Unregister-ScheduledTask -TaskName '$taskName'" -ForegroundColor White
Write-Host ""
Write-Host "You can also manage it in Task Scheduler GUI:" -ForegroundColor Yellow
Write-Host "  Press Win+R -> type 'taskschd.msc' -> Enter" -ForegroundColor White
Write-Host "  Look for '$taskName' in the task list" -ForegroundColor White
