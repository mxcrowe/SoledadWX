# Registers the Micro-forecast breadboard collector as a Windows scheduled task.
# Run once, in PowerShell, as the station's user (no admin needed).
#
# - Every hour, on the hour, while you're logged on. No password is stored.
# - It does NOT wake the machine. If Matrix was asleep at the hour, it runs
#   once soon after waking (StartWhenAvailable); the collector itself records
#   the hours it missed as gaps.
# - pythonw: no console window flashes up each hour.
# - At most 10 minutes per run; a second copy never starts alongside a running one.
#
# Remove it with:  Unregister-ScheduledTask -TaskName 'SoledadWX forecast collector' -Confirm:$false

$python = 'E:\Reference\Python-3.11.8\pythonw.exe'
$script = 'D:\Dev\SoledadWX\Dashboard\Forecast\collector\collect.py'

$action   = New-ScheduledTaskAction -Execute $python -Argument "-I `"$script`" collect" `
                                    -WorkingDirectory (Split-Path $script)
$trigger  = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddHours((Get-Date).Hour + 1) `
                                     -RepetitionInterval (New-TimeSpan -Hours 1)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
                                         -DontStopIfGoingOnBatteries `
                                         -ExecutionTimeLimit (New-TimeSpan -Minutes 10) `
                                         -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName 'SoledadWX forecast collector' `
    -Description 'Micro-forecast breadboard: saves NWS and model forecasts hourly into data\forecasts\forecasts.db' `
    -Action $action -Trigger $trigger -Settings $settings -Principal $principal
