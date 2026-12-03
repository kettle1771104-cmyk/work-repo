$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '../tools/task_status.ps1')
function Assert-Equal($Actual,$Expected,$Case) {
    if ($Actual -cne $Expected) { throw "fixture failed: $Case" }
    Write-Output "PASS: $Case"
}
$expected=[pscustomobject]@{execute='fixture.exe';arguments='synthetic';working_directory='C:\fixture';user_id='dummy';enabled=$true;window_start_utc='2026-01-01T10:00:00Z';due_utc='2026-01-01T10:10:00Z'}
$now=[DateTimeOffset]::Parse('2026-01-01T10:20:00Z')
$task=[pscustomobject]@{Actions=@([pscustomobject]@{Execute='fixture.exe';Arguments='synthetic';WorkingDirectory='C:\fixture'});Principal=[pscustomobject]@{UserId='dummy'};Settings=[pscustomobject]@{Enabled=$true};State='Ready'}
$info=[pscustomobject]@{LastRunTime=([DateTimeOffset]::Parse('2026-01-01T10:05:00Z')).UtcDateTime;NextRunTime=([DateTimeOffset]::Parse('2026-01-02T10:05:00Z')).UtcDateTime;LastTaskResult=0}
$r=Get-TaskStatus $task $info $expected $now
Assert-Equal $r.registration 'matched' 'registration'
Assert-Equal $r.execution 'scheduler_reported_zero' 'zero result'
Assert-Equal $r.application_success 'not_checked' 'application outcome separate'
Assert-Equal $r.deadline 'started_in_window' 'on-time start'
$serialized=$r | ConvertTo-Json -Depth 5
Assert-Equal ($serialized -match 'fixture\.exe|synthetic|dummy|C:\\\\fixture') $false 'redacted metadata'
$task.Actions[0].Arguments='different'
Assert-Equal (Get-TaskStatus $task $info $expected $now).registration 'mismatch' 'argument mismatch'
$task.Actions[0].Arguments='synthetic'
$task.Settings.Enabled=$false
Assert-Equal (Get-TaskStatus $task $info $expected $now).registration 'mismatch' 'disabled mismatch'
$task.Settings.Enabled=$true
$task.State='Running'
Assert-Equal (Get-TaskStatus $task $info $expected $now).execution 'in_progress' 'running takes precedence'
$task.State='Ready'
$info.LastTaskResult=267011
$info.LastRunTime=[datetime]'1999-11-30'
$r=Get-TaskStatus $task $info $expected $now
Assert-Equal $r.execution 'never_run' 'never run'
Assert-Equal $r.deadline 'overdue' 'missed window'
$info.LastTaskResult=5
$info.LastRunTime=([DateTimeOffset]::Parse('2026-01-01T10:15:00Z')).UtcDateTime
$r=Get-TaskStatus $task $info $expected $now
Assert-Equal $r.execution 'nonzero_result' 'nonzero result'
Assert-Equal $r.deadline 'started_late' 'late start'
Assert-Equal (Get-TaskStatus $task $null $expected $now).execution 'unknown' 'runtime query unavailable'
Assert-Equal (Get-TaskStatus $task $null $expected $now).deadline 'unknown' 'unknown deadline'
$info.LastTaskResult=0
$info.LastRunTime=([DateTimeOffset]::Parse('2026-01-01T09:59:00Z')).UtcDateTime
Assert-Equal (Get-TaskExitCode (Get-TaskStatus $task $info $expected $now)) 1 'stale success not accepted'
$info.LastRunTime=([DateTimeOffset]::Parse('2026-01-01T10:15:00Z')).UtcDateTime
Assert-Equal (Get-TaskExitCode (Get-TaskStatus $task $info $expected $now)) 1 'late zero not accepted'
$info.LastRunTime=[datetime]'1999-11-30'
Assert-Equal (Get-TaskStatus $task $info $expected $now).deadline 'unknown' 'unknown timestamp is not overdue'
$info.LastRunTime=([DateTimeOffset]::Parse('2026-01-01T10:05:00Z')).UtcDateTime
Assert-Equal (Get-TaskExitCode (Get-TaskStatus $task $info $expected $now)) 0 'matched and on-time zero'
$task.Settings.Enabled=$false; $expected.enabled=$false; $task.State='Disabled'
Assert-Equal (Get-TaskExitCode (Get-TaskStatus $task $info $expected $now)) 1 'disabled zero not accepted'
Write-Output '19 assertions passed'
