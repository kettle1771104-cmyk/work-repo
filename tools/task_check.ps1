# Read-only Task Scheduler diagnosis. No task mutations or launches.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$TaskName,
    [string]$TaskPath = '\',
    [Parameter(Mandatory=$true)][string]$ExpectedJson
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'task_status.ps1')
try {
    if ($TaskName -match '[*?\[\]\\]' -or $TaskPath -match '[*?\[\]]' -or
        -not $TaskPath.StartsWith('\') -or -not $TaskPath.EndsWith('\')) {
        throw 'invalid selector'
    }
    $item = Get-Item -LiteralPath $ExpectedJson
    if ($item.Length -gt 65536) { throw 'input too large' }
    $expected = Get-Content -LiteralPath $ExpectedJson -Raw -Encoding UTF8 | ConvertFrom-Json
    $tasks = @(Get-ScheduledTask -TaskPath $TaskPath -ErrorAction Stop |
        Where-Object { $_.TaskName -ceq $TaskName -and $_.TaskPath -ceq $TaskPath })
    if ($tasks.Count -eq 0) {
        $result = [ordered]@{ schema_version=1; registration='missing'; execution='not_checked'; application_success='not_checked' }
    } elseif ($tasks.Count -ne 1) {
        throw 'ambiguous task'
    } else {
        $task = $tasks[0]
        $info = $null
        try { $info = Get-ScheduledTaskInfo -InputObject $task -ErrorAction Stop } catch {}
        $result = Get-TaskStatus -Task $task -Info $info -Expected $expected -Now ([DateTimeOffset]::UtcNow)
    }
    $result | ConvertTo-Json -Depth 5
    if ($result.registration -eq 'matched' -and $result.execution -eq 'scheduler_reported_zero' -and $result.deadline -ne 'overdue') { exit 0 }
    exit 1
} catch {
    # Do not echo task name, paths, arguments, account, raw error or command output.
    '{"schema_version":1,"registration":"unknown","execution":"not_checked","application_success":"not_checked","error":"query_or_input_error"}'
    exit 2
}
