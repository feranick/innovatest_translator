; innot.nsi - the Windows installer of innovatest-translator (innot). Built by installer/build_installer.py:
;   makensis /DVERSION=<version> /DSTAGE=<staged files> /DOUTFILE=<setup exe> innot.nsi
; STAGE holds python\ (the embeddable Python with every package in Lib\site-packages, and tkinter), bin\ (launchers),
; docs\, examples\. Per machine, as dsxt's (its model): an administrator installs it in C:\Program Files\innot for
; every account; innot and innot-mcp on the machine's PATH (every account, SSH logins); the Start menu for every
; account (innot session: the session window, which runs the bridge, shows the request and STOP, and on a
; facility PC pairs users' chats; innot PowerShell, the guides; the admin page, their guide and Uninstall for administrators
; only); optionally the session at log-in. Each account keeps its own profile and results (~\innot, ~\innot_runs). Python does the rest
; (innovatest_translator.winsetup): checks, the instrument's own (TEMPLATE: winsetup.instrument_checks), precompiling, PATH,
; connect.txt. The facility session's port (8933, TCP) is opened in the firewall for users' chats (an optional
; section); the facility folder (C:\ProgramData\innot, `innot admin init`: an optional section) is kept on
; uninstall. From instront's (labt 2026.12.10.22), itself from dsxt's.

Unicode true
SetCompressor /SOLID lzma
ManifestDPIAware true

!ifndef VERSION
  !error "VERSION is not defined: build with installer/build_installer.py"
!endif
!ifndef STAGE
  !error "STAGE is not defined: build with installer/build_installer.py"
!endif
!ifndef OUTFILE
  !define OUTFILE "innot-setup-${VERSION}.exe"
!endif
!ifdef NSIS_WIN32_MAKENSIS
  !define STAGEFILES "${STAGE}\*"
!else
  !define STAGEFILES "${STAGE}/*"
!endif

!define APPNAME "innovatest-translator (innot)"
!define PUBLISHER "Nicola Ferralis"
!define UNINSTKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\innot"
!define PY "$INSTDIR\python\python.exe"

Name "${APPNAME} ${VERSION}"
OutFile "${OUTFILE}"
InstallDir "$PROGRAMFILES64\innot"
InstallDirRegKey HKLM "Software\innot" "InstallDir"
RequestExecutionLevel admin
BrandingText "${APPNAME} ${VERSION}"
ShowInstDetails show
ShowUninstDetails show

VIProductVersion "${VERSION}"
VIAddVersionKey "ProductName" "${APPNAME}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "FileDescription" "${APPNAME} installer"
VIAddVersionKey "CompanyName" "${PUBLISHER}"
VIAddVersionKey "LegalCopyright" "${PUBLISHER}"

!include "MUI2.nsh"
!include "x64.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"
!include "Sections.nsh"

!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "${APPNAME} ${VERSION}"
!define MUI_WELCOMEPAGE_TEXT "This installs innot for every account on this PC: LLM apps run the Innovatest (Innovatest Nemesis 5100GS2) through Impressions, each action that changes the instrument after a person's go-ahead, with what the instrument did read back.$\r$\n$\r$\nIt goes to $INSTDIR (the next page can change it), with its own Python and every package. Each account keeps its own profile and results; Impressions can stay open.$\r$\n$\r$\ninnot's running processes are ended for the update (a running request is stopped cleanly first)."
!define MUI_FINISHPAGE_TITLE "innot is installed"
!define MUI_FINISHPAGE_TEXT "Next steps:$\r$\n$\r$\n1. Start > innot > innot session, in the account where Impressions runs (or tick 'the session at log-in'): it runs the bridge.$\r$\n2. A person who knows the instrument: innot profile show, then innot profile set reviewed true.$\r$\n3. A first look: Start > innot > innot PowerShell, then innot instrument.$\r$\n4. The Claude app here (innot-mcp) or on another computer: connect.txt has its entry (innot-mcp over SSH)."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Show how to connect from another computer"
!define MUI_FINISHPAGE_RUN_FUNCTION OpenConnect
!define MUI_FINISHPAGE_SHOWREADME ""
!define MUI_FINISHPAGE_SHOWREADME_TEXT "Show the installation guide"
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION OpenGuide
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED

!define MUI_CUSTOMFUNCTION_ABORT ToolAbort
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; ------------------------------------------------------------------------------------------------ helpers

; Opens a file through Explorer, a process of its own (ls6t, 2026-11-23: ExecShell from the installer, which exits
; right after, showed nothing)
!macro OpenWithExplorer path
  ${If} ${FileExists} "${path}"
    Exec '"$WINDIR\explorer.exe" "${path}"'
  ${EndIf}
!macroend

Function OpenGuide
  !insertmacro OpenWithExplorer "$INSTDIR\docs\INSTALL.html"
FunctionEnd

Function OpenConnect
  ${If} ${FileExists} "$INSTDIR\connect.txt"
    Exec '"$WINDIR\notepad.exe" "$INSTDIR\connect.txt"'
  ${EndIf}
FunctionEnd

; Shortcuts only administrators see: their permissions without Users (well-known SIDs: any Windows language)
!macro AdminsOnly LNK
  nsExec::Exec 'icacls "${LNK}" /inheritance:r /grant:r *S-1-5-32-544:F *S-1-5-18:F'
  Pop $0
!macroend

; innot's own processes end first (innot-end.ps1: a running request gets STOP and up to 60 s to stop; then the
; bridge, the MCP servers the Claude app started over SSH, the session window from this folder end)
!macro EndTool
  ${If} ${FileExists} "$INSTDIR\python\python.exe"
    InitPluginsDir
    File "/oname=$PLUGINSDIR\innot-end.ps1" "innot-end.ps1"
    DetailPrint "Ending innot's running processes (a running request is stopped cleanly first)"
    nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "$PLUGINSDIR\innot-end.ps1" -InstDir "$INSTDIR"'
    Pop $0
    DetailPrint "innot-end.ps1: exit code $0 (0: none left)"
  ${EndIf}
!macroend

; python.exe still in use after that: its files cannot be replaced. $2 = "1" while it is.
!macro ToolLocked
  StrCpy $2 "0"
  ${If} ${FileExists} "$INSTDIR\python\python.exe"
    ClearErrors
    FileOpen $0 "$INSTDIR\python\python.exe" a
    ${If} ${Errors}
      StrCpy $2 "1"
    ${Else}
      FileClose $0
    ${EndIf}
  ${EndIf}
!macroend

; Up to 15 s of grace; still in use (processes this account cannot end, such as those Windows' SSH server started
; elevated): offer to run innot-end.ps1 again as an administrator (not in a silent install), then the Retry question.
!macro WaitUnlocked
  StrCpy $1 0
  ${Do}
    !insertmacro ToolLocked
    ${If} $2 == "0"
    ${OrIf} $1 > 30
      ${ExitDo}
    ${EndIf}
    IntOp $1 $1 + 1
    Sleep 500
  ${Loop}
  ${If} $2 == "1"
  ${AndIfNot} ${Silent}
    MessageBox MB_YESNO|MB_ICONQUESTION "innot is still running from $INSTDIR in processes this Windows account cannot end: most likely the Claude app's connection over SSH, which Windows runs with administrator rights.$\r$\n$\r$\nEnd them as an administrator now? (Windows asks for permission.)" IDNO innot_no_elevate
    DetailPrint "Ending innot's processes as an administrator"
    ExecShellWait "runas" "$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" '-NoProfile -ExecutionPolicy Bypass -File "$PLUGINSDIR\innot-end.ps1" -InstDir "$INSTDIR" -RunnerWaitS 10' SW_SHOWMINIMIZED
    StrCpy $1 0
    ${Do}
      !insertmacro ToolLocked
      ${If} $2 == "0"
      ${OrIf} $1 > 20
        ${ExitDo}
      ${EndIf}
      IntOp $1 $1 + 1
      Sleep 500
    ${Loop}
    innot_no_elevate:
  ${EndIf}
  ${Do}
    !insertmacro ToolLocked
    ${If} $2 == "0"
      ${ExitDo}
    ${EndIf}
    MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "An innot process from $INSTDIR could not be ended (another Windows user's, or one with administrator rights).$\r$\n$\r$\nEnd it (Task Manager, Details: python.exe from $INSTDIR\python), then press Retry." /SD IDCANCEL IDRETRY +2
    Abort "innot is still running: nothing was changed."
  ${Loop}
!macroend

; The previous version's folder moved aside, not deleted in place (phnt, 2026-12-02: a file deleted while something
; still has it open stays "delete pending" and the new one cannot be written); the old ones are deleted afterwards,
; and what cannot be yet at the next installation.
!macro MoveAside NAME
  ${If} ${FileExists} "$INSTDIR\${NAME}\*.*"
    StrCpy $1 0
    ${Do}
      ClearErrors
      Rename "$INSTDIR\${NAME}" "$INSTDIR\.old\${NAME}-$3"
      ${IfNot} ${Errors}
        ${ExitDo}
      ${EndIf}
      IntOp $1 $1 + 1
      ${If} $1 == 4
      ${OrIf} $1 == 12
        !insertmacro EndTool                   ; an innot started again meanwhile (the Claude app reconnecting)
      ${EndIf}
      ${If} $1 > 20
        DetailPrint "${NAME} could not be moved aside: deleted in place"
        RMDir /r "$INSTDIR\${NAME}"
        ${ExitDo}
      ${EndIf}
      Sleep 500
    ${Loop}
  ${EndIf}
!macroend

; While the files are replaced, innot-installing in the folder: an innot started meanwhile ends at once, on
; importing the package (innovatest_translator/__init__.py). Removed when the files are in, and if the installation fails or is cancelled;
; ignored when older than 15 minutes.
Function RemoveMarker
  Delete "$INSTDIR\innot-installing"
FunctionEnd

Function .onInstFailed
  Call RemoveMarker
FunctionEnd

Function ToolAbort                                  ; MUI's own .onUserAbort calls it (MUI_CUSTOMFUNCTION_ABORT)
  Call RemoveMarker
FunctionEnd

; ------------------------------------------------------------------------------------------------ sections

Section "innot (required)" SecCore
  SectionIn RO
  CreateDirectory "$INSTDIR"
  FileOpen $0 "$INSTDIR\innot-installing" w
  FileWrite $0 "innot ${VERSION} is being installed$\r$\n"
  FileClose $0
  !insertmacro EndTool
  !insertmacro WaitUnlocked
  SetOutPath "$INSTDIR"
  DetailPrint "Moving the previous version's program files aside (profiles and results are kept)"
  RMDir /r "$INSTDIR\.old"
  CreateDirectory "$INSTDIR\.old"
  System::Call "kernel32::GetTickCount() i .r3"
  !insertmacro MoveAside python
  !insertmacro MoveAside bin
  !insertmacro MoveAside docs
  !insertmacro MoveAside examples
  ; TEMPLATE: a folder the setup makes at the PC (instront's helper\) is moved aside too, and removed on uninstall
  File /r "${STAGEFILES}"
  Call RemoveMarker
  RMDir /r "$INSTDIR\.old"                         ; what is still held stays until the next installation
  WriteUninstaller "$INSTDIR\uninstall.exe"
  WriteRegStr HKLM "Software\innot" "InstallDir" "$INSTDIR"
  WriteRegStr HKLM "Software\innot" "Version" "${VERSION}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "${UNINSTKEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKLM "${UNINSTKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${UNINSTKEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegStr HKLM "${UNINSTKEY}" "QuietUninstallString" '"$INSTDIR\uninstall.exe" /S'
  WriteRegStr HKLM "${UNINSTKEY}" "URLInfoAbout" "https://github.com/feranick/innovatest_translator"
  WriteRegDWORD HKLM "${UNINSTKEY}" "NoModify" 1
  WriteRegDWORD HKLM "${UNINSTKEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKLM "${UNINSTKEY}" "EstimatedSize" "$0"
SectionEnd

Section "Add innot to every account's PATH" SecPath
SectionEnd

Section "Start menu for every account" SecMenu
  CreateDirectory "$SMPROGRAMS\innot"
  Delete "$SMPROGRAMS\innot\innot bridge.lnk"           ; labt 2026.12.10.22's: the bridge is in the session now
  CreateShortcut "$SMPROGRAMS\innot\innot session.lnk" "$INSTDIR\python\pythonw.exe" "-m innovatest_translator.cli session" \
    "$INSTDIR\python\pythonw.exe" 0
  CreateShortcut "$SMPROGRAMS\innot\innot view.lnk" "$INSTDIR\python\pythonw.exe" "-m innovatest_translator.cli view" \
    "$INSTDIR\python\pythonw.exe" 0
  CreateShortcut "$SMPROGRAMS\innot\innot PowerShell.lnk" "$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" \
    '-NoExit -NoLogo -ExecutionPolicy Bypass -File "$INSTDIR\bin\innot-shell.ps1"' "$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" 0
  CreateShortcut "$SMPROGRAMS\innot\innot guides.lnk" "$INSTDIR\docs"
  CreateShortcut "$SMPROGRAMS\innot\Connect from another computer (SSH).lnk" "$INSTDIR\connect.txt"
  CreateShortcut "$SMPROGRAMS\innot\innot admin page.lnk" "$INSTDIR\bin\innot.cmd" "admin" "$INSTDIR\python\python.exe" 0
  !insertmacro AdminsOnly "$SMPROGRAMS\innot\innot admin page.lnk"
  CreateShortcut "$SMPROGRAMS\innot\innot guide for administrators.lnk" "$INSTDIR\docs\ADMIN_GUIDE.html"
  !insertmacro AdminsOnly "$SMPROGRAMS\innot\innot guide for administrators.lnk"
  CreateShortcut "$SMPROGRAMS\innot\Uninstall innot.lnk" "$INSTDIR\uninstall.exe"
  !insertmacro AdminsOnly "$SMPROGRAMS\innot\Uninstall innot.lnk"
SectionEnd

; The session in the install folder itself (innot, 2026-12-18): on a PC whose C: is reset at every boot (the tester's,
; planning.md 0.3) the Start menu and desktop shortcuts are gone after a reboot, and this one, on D:, stays.
Section "-session in the install folder"
  CreateShortcut "$INSTDIR\innot session.lnk" "$INSTDIR\python\pythonw.exe" "-m innovatest_translator.cli session" \
    "$INSTDIR\python\pythonw.exe" 0
  ; Outside Program Files (D:\innot), the same at the top of that drive too, D:\innot session.lnk (his, 2026-12-18:
  ; one step less than opening D:\innot).
  StrLen $1 "$PROGRAMFILES64"
  StrCpy $2 "$INSTDIR" $1
  StrCmp $2 "$PROGRAMFILES64" session_drive_done
  StrLen $1 "$PROGRAMFILES"
  StrCpy $2 "$INSTDIR" $1
  StrCmp $2 "$PROGRAMFILES" session_drive_done
  StrCpy $3 "$INSTDIR" 3
  CreateShortcut "$3innot session.lnk" "$INSTDIR\python\pythonw.exe" "-m innovatest_translator.cli session" \
    "$INSTDIR\python\pythonw.exe" 0
  session_drive_done:
SectionEnd

; The session on the common desktop (Public Desktop: SetShellVarContext all, in .onInit), so every account that logs
; on finds it there (Nicola, 2026-12-15; labt 2026.12.15.4). The uninstaller removes it.
Section "Session on every account's desktop" SecDesktop
  CreateShortcut "$DESKTOP\innot session.lnk" "$INSTDIR\python\pythonw.exe" "-m innovatest_translator.cli session" \
    "$INSTDIR\python\pythonw.exe" 0
SectionEnd

; Unticked by default (as dsxt's): the session window then opens, minimized, at every log-in of every account, in
; that account's desktop session (where Impressions runs), with the bridge. A second session or bridge for the same
; folder brings the first forward or refuses (labt), so one serves.
Section /o "Start the session at log-in (every account)" SecLogin
  CreateShortcut "$SMSTARTUP\innot session.lnk" "$INSTDIR\python\pythonw.exe" "-m innovatest_translator.cli session --minimized" \
    "$INSTDIR\python\pythonw.exe" 0 SW_SHOWMINIMIZED
SectionEnd

Section "-old shortcuts"
  Delete "$SMSTARTUP\innot bridge.lnk"                        ; labt 2026.12.10.22's bridge at log-in
SectionEnd

; The facility session (labt): users' chats reach the session's HTTPS port from their own computers. On every network
; category: a rule for domain and private networks never applied on a PC whose network Windows calls Public (innot's
; tester, 2026-12-17). Tied to this setup's Python (pythonw.exe: the shortcuts; python.exe: `innot session` in its
; shell), whose earlier inbound rules go first: a Cancel on Windows' own question about it adds a block rule, which wins
; over an allow rule; a rule for the program keeps Windows from asking again (labt 2026.12.18.2; tls.firewall_commands).
Section "Open port 8933 for users' chats (facility PC)" SecFirewall
  nsExec::ExecToLog 'netsh advfirewall firewall delete rule name=all dir=in program="$INSTDIR\python\pythonw.exe"'
  Pop $0
  nsExec::ExecToLog 'netsh advfirewall firewall delete rule name=all dir=in program="$INSTDIR\python\python.exe"'
  Pop $0
  nsExec::ExecToLog 'netsh advfirewall firewall delete rule name="innot session"'
  Pop $0
  nsExec::ExecToLog 'netsh advfirewall firewall add rule name="innot session" dir=in action=allow program="$INSTDIR\python\pythonw.exe" protocol=TCP localport=8933 profile=any'
  Pop $0
  nsExec::ExecToLog 'netsh advfirewall firewall add rule name="innot session" dir=in action=allow program="$INSTDIR\python\python.exe" protocol=TCP localport=8933 profile=any'
  Pop $0
SectionEnd

; Unticked: an admin's choice, once. `innot admin init` (labt) makes C:\ProgramData\innot from this account's
; ~\innot (the reviewed profile), the first policy (nobody allowed; this account an admin), the session's certificate
; and the folders' permissions. Nothing is changed when the folder exists. After -setup: the packages must load first.
Section /o "Make this a facility PC (innot admin init)" SecFacility
SectionEnd

Section "-setup" SecSetup
  StrCpy $1 "--compile"
  ${If} ${SectionIsSelected} ${SecPath}
    StrCpy $1 "$1 --path"
  ${EndIf}
  DetailPrint "Setting up (checks, precompiling, PATH, connect.txt): a minute or two"
  nsExec::ExecToLog '"${PY}" -m innovatest_translator.winsetup install $1'
  Pop $0
  ${If} $0 == "1"
    MessageBox MB_OK|MB_ICONSTOP "The setup check failed: see the details above and $INSTDIR\install.log." /SD IDOK
    Abort "Setup check failed"
  ${ElseIf} $0 == "2"
    MessageBox MB_OK|MB_ICONEXCLAMATION "innot is installed, with warnings: see the details above (also in $INSTDIR\install.log)." /SD IDOK
  ${ElseIf} $0 != "0"
    MessageBox MB_OK|MB_ICONSTOP "The setup step could not run ($0): see $INSTDIR\install.log." /SD IDOK
    Abort "Setup step failed"
  ${EndIf}
SectionEnd

Section "-facility"
  ${If} ${SectionIsSelected} ${SecFacility}
    ${If} ${FileExists} "$COMMONPROGRAMDATA\innot\facility.json"
      DetailPrint "The facility folder exists already ($COMMONPROGRAMDATA\innot): kept as it is"
    ${Else}
      DetailPrint "innot admin init: the facility folder, its policy and certificate"
      nsExec::ExecToLog '"${PY}" -m innovatest_translator.cli admin init'
      Pop $0
      ${If} $0 != "0"
        MessageBox MB_OK|MB_ICONEXCLAMATION "innot admin init did not finish ($0): see the details above; it can be run again later (innot PowerShell, as an administrator)." /SD IDOK
      ${EndIf}
    ${EndIf}
  ${EndIf}
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecCore} "The innot commands, the session window with the bridge to Impressions, the facility's pairing and admin page (labt), the MCP server, a private Python with every package (mcp, labt, Tk), the guides and examples."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecPath} "innot and innot-mcp for every account, also over SSH (the Claude app's entry is then simply innot-mcp)."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecMenu} "Every account: innot session, innot view (the data, live), innot PowerShell, the guides, Connect from another computer. Administrators only: the admin page, their guide, Uninstall."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop} "innot session on the common desktop: every account that logs on to this PC sees it."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecLogin} "The session window (and its bridge) opens minimized at every log-in, in the desktop where Impressions runs. Off: open it from the Start menu, or with innot bridge start over SSH."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecFirewall} "A facility PC (innot admin init): the firewall lets users' chats reach innot session on TCP 8933 (every network: domain, private and public; this setup's Python only). Off: no one else can pair."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecFacility} "Once, by an administrator: innot admin init makes C:\ProgramData\innot (policy, usage, the session's certificate) from this account's profile. Kept as it is if it exists."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "innot needs 64-bit Windows (10 or 11)." /SD IDOK
    Abort
  ${EndIf}
  SetShellVarContext all
  SetRegView 64
  ; Which innot to update: the one Windows recorded, if it is still there; else an innot already on another drive
  ; (D: to Z:, checked directly). A PC whose C: is reset at every boot forgets the record (the tester, 2026-12-18:
  ; an update went to Program Files while D:\innot stayed as it was); with 2026.12.18.14 the setup again offered
  ; Program Files there although D:\innot held innot (2026.12.18.9's search went through GetDrives "HDD").
  ReadRegStr $0 HKLM "Software\innot" "InstallDir"
  ${If} $0 != ""
  ${AndIf} ${FileExists} "$0\uninstall.exe"
    StrCpy $INSTDIR $0
    Return
  ${EndIf}
  Call FindInnotOnDrive
FunctionEnd

; The first of D:\innot ... Z:\innot that holds an innot (its uninstall.exe, or its Python) becomes the folder offered.
; Not the system drive: there the default (Program Files) is offered anyway.
Function FindInnotOnDrive
  StrCpy $1 $WINDIR 2
  ${ForEach} $2 68 90 + 1                        ; "D" .. "Z"
    IntFmt $3 "%c" $2
    ${If} "$3:" != $1
      ${If} ${FileExists} "$3:\innot\uninstall.exe"
      ${OrIf} ${FileExists} "$3:\innot\python\pythonw.exe"
        StrCpy $INSTDIR "$3:\innot"
        Return
      ${EndIf}
    ${EndIf}
  ${Next}
FunctionEnd

; ------------------------------------------------------------------------------------------------ uninstall

Function un.onInit
  SetShellVarContext all
  SetRegView 64
FunctionEnd

Section "Uninstall"
  !insertmacro EndTool
  !insertmacro WaitUnlocked
  ${If} ${FileExists} "${PY}"
    DetailPrint "Removing the PATH entry"
    nsExec::ExecToLog '"${PY}" -m innovatest_translator.winsetup uninstall'
    Pop $0
  ${EndIf}
  RMDir /r "$SMPROGRAMS\innot"
  Delete "$DESKTOP\innot session.lnk"
  Delete "$SMSTARTUP\innot session.lnk"
  Delete "$SMSTARTUP\innot bridge.lnk"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\bin"
  RMDir /r "$INSTDIR\docs"
  RMDir /r "$INSTDIR\examples"
  RMDir /r "$INSTDIR\.old"
  Delete "$INSTDIR\innot-installing"
  Delete "$INSTDIR\innot session.lnk"
  StrCpy $3 "$INSTDIR" 3
  Delete "$3innot session.lnk"                                  ; D:\innot session.lnk (outside Program Files)
  Delete "$INSTDIR\install.log"
  Delete "$INSTDIR\connect.txt"
  Delete "$INSTDIR\VERSION.txt"
  Delete "$INSTDIR\uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKLM "${UNINSTKEY}"
  DeleteRegKey HKLM "Software\innot"
  nsExec::ExecToLog 'netsh advfirewall firewall delete rule name="innot session"'
  Pop $0
  nsExec::ExecToLog 'netsh advfirewall firewall delete rule name=all dir=in program="$INSTDIR\python\pythonw.exe"'
  Pop $0
  nsExec::ExecToLog 'netsh advfirewall firewall delete rule name=all dir=in program="$INSTDIR\python\python.exe"'
  Pop $0
  DetailPrint "Kept: every account's profile and results (~\innot, ~\innot_runs), and the facility folder (C:\ProgramData\innot) if there is one."
SectionEnd
