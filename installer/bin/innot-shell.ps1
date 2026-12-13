# innot-shell.ps1 - a PowerShell window with the innot commands (Start menu: "innot PowerShell"; installed by innot-setup)
$bin = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:Path = "$bin;" + $env:Path
Set-Location $HOME
$host.UI.RawUI.WindowTitle = "innot"
Write-Host "innot (innovatest-translator)" -ForegroundColor Cyan
& "$bin\innot.cmd" --version
Write-Host ""
Write-Host "  innot session                the session window: the bridge, the request, the go-ahead, STOP"
Write-Host "  innot bridge start | stop    the session window opened in this account's desktop (also over SSH) | the task removed"
Write-Host "  innot bridge at-logon        the session window at each log-in of this account"
Write-Host "  innot bridge status | ping   is it running, which version | one round trip through it"
Write-Host "  innot instrument             the Innovatest now (read only)"
Write-Host "  innot connect                the Claude app's entry for another computer (innot-mcp over SSH)"
Write-Host "  innot format                 the study format"
Write-Host "  innot run FILE / study-status ID / cancel ID"
Write-Host "  innot --help                 every command"
Write-Host ""
Write-Host "Guides: $bin\..\docs   Examples: $bin\..\examples   Connect from another computer: $bin\..\connect.txt"
Write-Host "Your profile: $HOME\innot   Results: $HOME\innot_runs"
Write-Host ""
