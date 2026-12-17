param([string]$Started, [string]$Ended)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$begin = [DateTimeOffset]::FromUnixTimeSeconds([long][Math]::Floor([double]::Parse($Started, [Globalization.CultureInfo]::InvariantCulture))).LocalDateTime
$finish = [DateTimeOffset]::FromUnixTimeSeconds([long][Math]::Ceiling([double]::Parse($Ended, [Globalization.CultureInfo]::InvariantCulture) + 10)).LocalDateTime
$records = @(Get-WinEvent -FilterHashtable @{LogName='Application'; ProviderName='Application Error'; Id=1000; StartTime=$begin; EndTime=$finish} -ErrorAction SilentlyContinue)
[Console]::Write('<Events>')
foreach ($record in $records) { [Console]::Write($record.ToXml()) }
[Console]::Write('</Events>')
