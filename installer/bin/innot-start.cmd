@echo off
rem innot-start.cmd: innot on a PC where only a data drive keeps what is written (planning.md 0.3: the tester's C:
rem is reset at every boot, D: lasts). Install the setup to D:\innot, then run this after each boot (D:\innot\bin):
rem   - innot's folders beside the installation: D:\innot-data\home, \runs, \facility (nothing innot keeps on C:)
rem   - one UAC prompt, for what needs an administrator: the firewall rule for TCP 8933 (gone at each boot) and,
rem     the first time only, the facility (innot admin init) and its admin page, to allow your account
rem   - innot session (never elevated, nor its bridge), then a check that the port answers on this PC
rem The elevated part is this file again ("elevated"): it finds the same folders from its own place.
setlocal EnableExtensions
for %%I in ("%~dp0..") do set "INST=%%~fI"
set "DATA=%INST%-data"
set "INNOT_HOME=%DATA%\home"
set "INNOT_OUT=%DATA%\runs"
set "INNOT_FACILITY=%DATA%\facility"
set "PY=%INST%\python\python.exe"
set "PYW=%INST%\python\pythonw.exe"
set "RULE=innot session"
set "PORT=8933"

if /i not "%INST:Program Files=%"=="%INST%" (
  echo innot-start is for a PC where only another drive lasts ^(innot installed to D:\innot^).
  echo Installed in Program Files, use the Start menu's innot session instead.
  pause
  exit /b 1
)
if /i "%~1"=="elevated" goto elevated

if not exist "%DATA%" mkdir "%DATA%"
echo innot from %INST%; its folders in %DATA%
echo Asking Windows for an administrator: the firewall rule for TCP %PORT%, and the facility the first time.
powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList 'elevated' -Verb RunAs -Wait"
if errorlevel 1 echo The administrator's part did not run: other computers cannot reach innot session until it does.
if not exist "%INNOT_FACILITY%\facility.json" (
  echo No facility in %INNOT_FACILITY%: innot session runs for this PC only ^(no pairing from other computers^).
)
start "" "%PYW%" -m innovatest_translator.cli session
goto check

:elevated
echo innot, as an administrator: the firewall rule and the facility
netsh advfirewall firewall show rule name="%RULE%" >nul 2>&1
if errorlevel 1 (
  netsh advfirewall firewall add rule name="%RULE%" dir=in action=allow protocol=TCP localport=%PORT% profile=domain,private
  if errorlevel 1 (echo The firewall rule could not be added.) else (echo Firewall: TCP %PORT% open for domain and private networks, until the next reboot.)
) else (
  echo Firewall: the rule for TCP %PORT% is there.
)
if not exist "%INNOT_FACILITY%\facility.json" (
  "%PY%" -m innovatest_translator.cli admin init
  echo.
  echo The admin page opens next. Under Users, allow your own account ^(Own row, or Edit: allowed^), then come back here.
  start "" "%PY%" -m innovatest_translator.cli admin
)
echo.
pause
exit /b 0

:check
echo.
echo Waiting for innot session to listen on %PORT%...
timeout /t 8 /nobreak >nul
powershell -NoProfile -Command "Get-NetConnectionProfile | Format-Table Name,NetworkCategory -AutoSize"
echo (the rule covers Domain and Private networks: a Public network is not let in)
netstat -ano | findstr /r /c:":%PORT% .*LISTENING" >nul
if errorlevel 1 (
  echo Not listening on %PORT%: see the session window ^(no facility, or this account not allowed^).
) else (
  echo Listening on %PORT%.
  curl.exe -sk -o nul -w "This PC's own HTTPS answer: %%{http_code}\n" https://%COMPUTERNAME%:%PORT%/
)
echo.
echo From another computer, the connection test ^(an answer means the firewall lets it in^):
echo   curl -k https://%COMPUTERNAME%:%PORT%/
ipconfig | findstr /i "IPv4"
echo.
pause
exit /b 0
