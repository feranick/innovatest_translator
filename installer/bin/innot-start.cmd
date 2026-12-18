@echo off
rem innot-start.cmd: innot on a PC where only a data drive keeps what is written (planning.md 0.3: the tester's C:
rem is reset at every boot, D: lasts). Install the setup to D:\innot, then run this after each boot (D:\innot\bin):
rem   - innot's folders beside the installation: D:\innot-data\home, \runs, \facility (nothing innot keeps on C:)
rem   - one UAC prompt, for what needs an administrator: the firewall rule for TCP 8933 (gone at each boot; any network) and,
rem     the first time only, the facility (innot admin init) and its admin page, to allow your account
rem   - innot session (never elevated, nor its bridge), then a check that the port answers on this PC
rem The elevated part is this file again ("elevated"): it finds the same folders from its own place.
rem Since innot 2026.12.18.3 the shortcut "innot session" in D:\innot does the same by itself (the folders, and the
rem firewall rule with one UAC prompt per boot): this file is for the first time (the facility) and for checks.
rem `innot-start.cmd admin`: the admin page alone (one UAC prompt), on the same facility; its address is printed
rem (paste it in D:\FirefoxPortable's Firefox if no browser opens). `innot-start.cmd address NAME-OR-IP`: the
rem session's address, without the page.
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
if /i "%~1"=="elevated-admin" goto elevatedadmin
if /i "%~1"=="elevated-address" goto elevatedaddress
if /i "%~1"=="address" (
  if "%~2"=="" (
    echo innot-start.cmd address NAME-OR-IP: the address other computers reach this PC at, in the session line.
    exit /b 1
  )
  echo The session's address: %~2. Asking Windows for an administrator.
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList 'elevated-address','%~2' -Verb RunAs -Wait"
  exit /b 0
)
if /i "%~1"=="admin" (
  echo The admin page of the facility in %INNOT_FACILITY%: asking Windows for an administrator.
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList 'elevated-admin' -Verb RunAs"
  exit /b 0
)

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
rem The rule: inbound TCP %PORT% to innot's own pythonw.exe and python.exe only, on any network category (the tester's
rem network is "Public": a Domain/Private rule never applied there, 2026-12-17). Tied to the programs, so Windows does not
rem ask about pythonw.exe or python.exe; any earlier rule for them is removed first (a "Cancel" on that question adds a
rem block rule, and a block rule wins over an allow rule). Gone at the next reboot with the rest of C:.
netsh advfirewall firewall delete rule name=all dir=in program="%PYW%" >nul 2>&1
netsh advfirewall firewall delete rule name=all dir=in program="%PY%" >nul 2>&1
netsh advfirewall firewall delete rule name="%RULE%" >nul 2>&1
set "FWERR=0"
netsh advfirewall firewall add rule name="%RULE%" dir=in action=allow program="%PYW%" protocol=TCP localport=%PORT% profile=any
if errorlevel 1 set "FWERR=1"
netsh advfirewall firewall add rule name="%RULE%" dir=in action=allow program="%PY%" protocol=TCP localport=%PORT% profile=any
if errorlevel 1 set "FWERR=1"
if "%FWERR%"=="1" (echo The firewall rule could not be added.) else (echo Firewall: TCP %PORT% open to innot session on every network, until the next reboot.)
if not exist "%INNOT_FACILITY%\facility.json" (
  "%PY%" -m innovatest_translator.cli admin init
  echo.
  echo The admin page opens next. Under Users, allow your own account ^(Own row, or Edit: allowed^), then come back here.
  start "" "%PY%" -m innovatest_translator.cli admin
)
echo.
pause
exit /b 0

:elevatedadmin
rem `innot-start.cmd admin`: the admin page on the facility beside the installation (an administrator's own Command
rem Prompt would look in C:\ProgramData). Users, limits, and "For users": the session's address (an IP where the
rem PC's name is not in the DNS, as the tester's).
"%PY%" -m innovatest_translator.cli admin
pause
exit /b 0

:elevatedaddress
rem `innot-start.cmd address NAME-OR-IP`: what the admin page's "For users" Save does (labt's set_address: the
rem policy's address, the certificate made again with it), without a browser (the tester has none registered).
"%PY%" -c "import sys; from lab_translator import adminpanel as A; from innovatest_translator.facility import FAC; print(A.Local(FAC).act('set_address', {'address': sys.argv[1]}))" "%~2"
echo Then: End session in the session window, and run innot-start.cmd again (the line shows the address).
pause
exit /b 0

:check
echo.
echo Waiting for innot session to listen on %PORT%...
timeout /t 8 /nobreak >nul
powershell -NoProfile -Command "Get-NetConnectionProfile | Format-Table Name,NetworkCategory -AutoSize"
netstat -ano | findstr /r /c:":%PORT% .*LISTENING" >nul
if errorlevel 1 (
  echo Not listening on %PORT%: see the session window ^(no facility, or this account not allowed^).
) else (
  echo Listening on %PORT%.
  "%PY%" -m innovatest_translator.portcheck https://%COMPUTERNAME%:%PORT%/
)
echo.
echo From another computer, the connection test ^(an answer means the firewall lets it in^):
echo   curl -k https://%COMPUTERNAME%:%PORT%/
ipconfig | findstr /i "IPv4"
echo.
pause
exit /b 0
