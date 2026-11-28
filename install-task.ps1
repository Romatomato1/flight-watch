# Registers a Windows scheduled task that runs a check at 8:00 and 18:00 daily
# (and catches up after the PC was asleep/off). Re-run to update; -Remove to delete.
param([switch]$Remove, [string[]]$Times = @("08:00", "18:00"))

$name = "FlightWatch"
if ($Remove) { Unregister-ScheduledTask -TaskName $name -Confirm:$false; "Removed $name"; return }

$python = (Get-Command python).Source
$pythonw = Join-Path (Split-Path $python) "pythonw.exe"
if (-not (Test-Path $pythonw)) { $pythonw = $python }

$action   = New-ScheduledTaskAction -Execute $pythonw -Argument "-m flightwatch check" -WorkingDirectory $PSScriptRoot
$triggers = $Times | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ }
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
            -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName $name -Action $action -Trigger $triggers -Settings $settings `
    -Description "Cheap flight monitor (repos/flight-watch)" -Force | Out-Null
"Registered $name at $($Times -join ', ') using $pythonw"
