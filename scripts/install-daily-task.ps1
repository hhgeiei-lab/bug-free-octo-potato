param(
    [string]$TaskName = "YouTubeAutoStudio-Daily",
    [string]$StartTime = "09:00"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = (Get-Command py.exe -ErrorAction Stop).Source
$action = New-ScheduledTaskAction `
    -Execute $python `
    -Argument "`"$root\src\daily_run.py`"" `
    -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Daily -At $StartTime
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 2)

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger `
    -Principal $principal -Settings $settings -Description "Generate an original dramatic story video with characters and suspense, then publish it public on YouTube." -Force | Out-Null
Write-Output "Registered daily task '$TaskName' at $StartTime. It generates dramatic story videos and publishes public with owner OAuth."
