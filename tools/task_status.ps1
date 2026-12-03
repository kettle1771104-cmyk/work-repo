# Functions shared by the read-only CLI and synthetic tests.
function Convert-TaskTime($Value) {
    if ($null -eq $Value -or $Value -isnot [datetime] -or $Value.Year -lt 2000) { return $null }
    if ($Value.Kind -eq [DateTimeKind]::Utc) { return ([DateTimeOffset]$Value).ToUniversalTime() }
    $local = [datetime]::SpecifyKind($Value,[DateTimeKind]::Unspecified)
    $zone = [TimeZoneInfo]::Local
    if ($zone.IsAmbiguousTime($local) -or $zone.IsInvalidTime($local)) { return $null }
    return ([DateTimeOffset]::new($local,$zone.GetUtcOffset($local))).ToUniversalTime()
}
function Get-TaskStatus {
    param($Task,$Info,$Expected,[DateTimeOffset]$Now)
    foreach ($key in @('execute','arguments','working_directory','user_id')) {
        if ($Expected.$key -isnot [string]) { throw 'expected fields required' }
    }
    if ($Expected.enabled -isnot [bool]) { throw 'expected enabled required' }
    if (-not $Expected.execute -or -not $Expected.user_id) { throw 'expected identity required' }
    $actions = @($Task.Actions)
    $checks = [ordered]@{
        enabled = ($Task.Settings.Enabled -is [bool] -and $Task.Settings.Enabled -eq $Expected.enabled)
        single_action = ($actions.Count -eq 1 -and $null -ne $actions[0] -and $actions[0].Execute -is [string])
        execute = $false; arguments = $false; working_directory = $false
        principal = ($Task.Principal.UserId -ieq $Expected.user_id)
    }
    if ($checks.single_action) {
        $checks.execute = ($actions[0].Execute -ieq $Expected.execute)
        $checks.arguments = ([string]$actions[0].Arguments -ceq $Expected.arguments)
        $checks.working_directory = ([string]$actions[0].WorkingDirectory -ieq $Expected.working_directory)
    }
    $registration = if ($checks.Values -contains $false) {'mismatch'} else {'matched'}
    $last = $null; $next = $null; $code = $null
    if ($null -ne $Info) {
        $last = Convert-TaskTime $Info.LastRunTime
        $next = Convert-TaskTime $Info.NextRunTime
        if ($null -ne $Info.LastTaskResult) { $code = [long]$Info.LastTaskResult }
    }
    $state = [string]$Task.State
    $safeState = if ($state -in @('Ready','Running','Disabled','Queued','Unknown')) {$state} else {'Unknown'}
    $execution = if ($state -eq 'Running' -or $state -eq 'Queued') {'in_progress'}
        elseif ($code -eq 267011) {'never_run'}
        elseif ($null -eq $last -or $null -eq $code -or $last -gt $Now) {'unknown'}
        elseif ($code -eq 0) {'scheduler_reported_zero'}
        elseif ($code -ge 267008 -and $code -le 267016) {'scheduler_status'}
        else {'nonzero_result'}
    $deadline = 'not_checked'
    if ($null -ne $Expected.due_utc -or $null -ne $Expected.window_start_utc) {
        if ($Expected.due_utc -isnot [string] -or $Expected.window_start_utc -isnot [string] -or
            $Expected.due_utc -notmatch 'Z$' -or $Expected.window_start_utc -notmatch 'Z$') { throw 'explicit UTC window required' }
        $due = [DateTimeOffset]::Parse($Expected.due_utc,[Globalization.CultureInfo]::InvariantCulture)
        $start = [DateTimeOffset]::Parse($Expected.window_start_utc,[Globalization.CultureInfo]::InvariantCulture)
        if ($due -lt $start) { throw 'invalid window' }
        # LastRunTime is a start time, not a completion timestamp.
        $deadline = if ($null -ne $last -and $last -ge $start -and $last -le $Now) {
            if ($last -gt $due) {'started_late'} else {'started_in_window'}
        } elseif ($Now -le $due) {'pending'} elseif ($null -eq $Info -or ($null -eq $last -and $code -ne 267011) -or ($null -ne $last -and $last -gt $Now)) {'unknown'} else {'overdue'}
    }
    [ordered]@{
        schema_version=1; registration=$registration; checks=$checks
        enabled=($Task.Settings.Enabled -eq $true); scheduler_state=$safeState
        execution=$execution; deadline=$deadline
        observed_utc=$Now.ToUniversalTime().ToString('o')
        timezone=[TimeZoneInfo]::Local.Id
        last_start_utc=if ($null -ne $last) {$last.ToString('o')} else {$null}
        next_start_utc=if ($null -ne $next) {$next.ToString('o')} else {$null}
        result_code=$code; application_success='not_checked'
    }
}

function Get-TaskExitCode($Result) {
    if ($Result.registration -eq 'matched' -and $Result.enabled -eq $true -and
        $Result.scheduler_state -eq 'Ready' -and $Result.execution -eq 'scheduler_reported_zero' -and
        $Result.deadline -in @('not_checked','started_in_window')) { return 0 }
    return 1
}
