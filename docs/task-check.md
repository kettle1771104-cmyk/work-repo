# Read-only Windows task check (#13)

Windows PowerShell 5.1, ScheduledTasks module. In an authorized local environment, save an expected JSON file privately:
```json
{"execute":"fixture.exe","arguments":"synthetic","working_directory":"C:\\fixture","user_id":"dummy","enabled":true,"window_start_utc":"2026-01-01T10:00:00Z","due_utc":"2026-01-01T10:10:00Z"}
```
Run `powershell -NoProfile -File tools/task_check.ps1 -TaskName 'Example' -TaskPath '\' -ExpectedJson expected.json` on the target computer. Do not bypass execution policy. No task is created, changed, deleted or started. Exact task name/path, no wildcard input; a successful folder query without a matching entry reports missing. Query failures are unknown. Expected metadata must remain local. Commands/working directory/principal compare case-insensitively, arguments exactly; no expansion or equivalence of account SID/name. Single executable action only. Window timestamps optional together, UTC strings; window checks start time, not completion time.

Output omits task name, account, commands, paths, arguments and raw errors; includes match flags, scheduler state, result code, time zone and UTC times. Timestamps with ambiguous/invalid local DST conversion or sentinel before 2000 are unknown. 0x41303 means never run; other scheduler status codes distinguished from generic nonzero. Zero is scheduler-reported result, not proof of intended application behavior. Independent application receipt remains necessary. Exit 0 requires matched config, scheduler-reported zero, and no overdue window; other cases 1, input/query error 2. Do not equate exit 0 with complete task success; check deadline, enabled/state and application receipt. No event-log correlation or recurrence interpretation. Actual computer access and identity permissions remain unverified.

Microsoft references: https://learn.microsoft.com/en-us/powershell/module/scheduledtasks/get-scheduledtask and https://learn.microsoft.com/en-us/powershell/module/scheduledtasks/get-scheduledtaskinfo and https://learn.microsoft.com/en-us/windows/win32/taskschd/task-scheduler-error-and-success-constants .

Verification: fixed synthetic PowerShell objects, no real task registration. Local environment lacks PowerShell; no local red-green run. Windows fixture CI pending. No actual owner task inspected, no independent review.
