Unicode true
!include MUI2.nsh
!include LogicLib.nsh
!include FileFunc.nsh
Name "Hangar Ledger"
OutFile "build/HangarLedger-Setup-${VERSION}.exe"
InstallDir "$LOCALAPPDATA\Programs\Hangar Ledger"
InstallDirRegKey HKCU "Software\Hangar Ledger" "Folder"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "Unofficial fan project"
VIProductVersion "${VERSION}.0"
VIAddVersionKey ProductName "Hangar Ledger"
VIAddVersionKey FileDescription "Hangar Ledger setup"
VIAddVersionKey FileVersion "${VERSION}"
VIAddVersionKey LegalCopyright "Unofficial fan project"
!define MUI_ICON "icon.ico"
!define MUI_UNICON "icon.ico"
!define MUI_PAGE_HEADER_TEXT "Before you install"
!define MUI_PAGE_HEADER_SUBTEXT "What Hangar Ledger does, its limits, and your data."
!define MUI_LICENSEPAGE_TEXT_TOP " "
!define MUI_LICENSEPAGE_TEXT_BOTTOM "Click Next to continue."
!define MUI_LICENSEPAGE_BUTTON "&Next >"
!insertmacro MUI_PAGE_LICENSE "about.txt"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\Hangar Ledger.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Open Hangar Ledger"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!define UN "Software\Microsoft\Windows\CurrentVersion\Uninstall\Hangar Ledger"

!macro CloseApp
  IfFileExists "$INSTDIR\runtime\python.exe" 0 +3
  nsExec::Exec '"$INSTDIR\runtime\python.exe" "$INSTDIR\app\main.py" --stop'
  Pop $0
!macroend

; started by the app's own Update now button: open the app again afterwards
!macro Reopen
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/UPDATE" $1
  ${IfNot} ${Errors}
  ${AndIf} ${FileExists} "$INSTDIR\Hangar Ledger.exe"
    SetOutPath "$INSTDIR"
    Exec '"$INSTDIR\Hangar Ledger.exe"'
  ${EndIf}
!macroend
Function .onInstSuccess
  !insertmacro Reopen
FunctionEnd
Function .onInstFailed
  !insertmacro Reopen
FunctionEnd

Section
  !insertmacro CloseApp
  ; only this app's own folders are replaced: anything else in the folder is left alone
  ${If} ${FileExists} "$INSTDIR\Hangar Ledger.exe"
    RMDir /r "$INSTDIR\runtime"
    RMDir /r "$INSTDIR\app"
  ${EndIf}
  SetOutPath "$INSTDIR"
  File /r "build\Hangar Ledger\*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\Hangar Ledger.lnk" "$INSTDIR\Hangar Ledger.exe"
  WriteRegStr HKCU "Software\Hangar Ledger" "Folder" "$INSTDIR"
  WriteRegStr HKCU "${UN}" "DisplayName" "Hangar Ledger"
  WriteRegStr HKCU "${UN}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UN}" "DisplayIcon" "$INSTDIR\icon.ico"
  WriteRegStr HKCU "${UN}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UN}" "InstallLocation" "$INSTDIR"
  WriteRegDWORD HKCU "${UN}" "NoModify" 1
  WriteRegDWORD HKCU "${UN}" "NoRepair" 1
  WriteRegDWORD HKCU "${UN}" "EstimatedSize" 60000
SectionEnd

Section Uninstall
  !insertmacro CloseApp
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\app"
  Delete "$INSTDIR\Hangar Ledger.exe"
  Delete "$INSTDIR\icon.ico"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\Hangar Ledger.lnk"
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "Hangar Ledger"
  DeleteRegKey HKCU "Software\Hangar Ledger"
  DeleteRegKey HKCU "${UN}"
  ${If} ${FileExists} "$LOCALAPPDATA\HangarLedger\*.*"
    MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "Delete your ledger, backups and scans too?$\r$\n$\r$\nChoose No to keep them for next time." /SD IDNO IDNO keep
    RMDir /r "$LOCALAPPDATA\HangarLedger"
    keep:
  ${EndIf}
SectionEnd
