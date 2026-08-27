' Create / remove SafeLock shortcuts.
'
' Why VBScript instead of PowerShell:
'
'   This machine runs powershell.exe in ConstrainedLanguage mode
'   (enforced by AppLocker / WDAC policy). In that mode
'   `New-Object -ComObject WScript.Shell` throws NotSupportedException,
'   so the shortcuts were never created -- while the installer happily
'   printed "creating shortcuts..." and moved on.
'
'   cscript is not affected by that policy and ships with Windows.
'
' Why this file is pure ASCII:
'
'   cscript reads .vbs using the system ANSI codepage. A UTF-8 file with
'   Chinese comments would be mangled into a syntax error -- the same
'   class of failure this file exists to avoid. All Chinese output is
'   printed by the .cmd instead.
'
' Usage:
'   cscript //nologo shortcuts.vbs <targetDir> [iconPath]
'   cscript //nologo shortcuts.vbs --remove

Option Explicit

Dim sh, fso, args, targetDir, iconPath, exePath
Dim desktopLnk, startMenuLnk, missing

Set sh  = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
Set args = WScript.Arguments

desktopLnk   = sh.SpecialFolders("Desktop") & "\SafeLock.lnk"
startMenuLnk = sh.SpecialFolders("Programs") & "\SafeLock.lnk"

If args.Count = 0 Then
    WScript.Echo "[error] missing target directory"
    WScript.Quit 1
End If

If LCase(args(0)) = "--remove" Then
    If fso.FileExists(desktopLnk)   Then fso.DeleteFile desktopLnk, True
    If fso.FileExists(startMenuLnk) Then fso.DeleteFile startMenuLnk, True
    WScript.Quit 0
End If

targetDir = args(0)
If args.Count > 1 Then iconPath = args(1) Else iconPath = ""

exePath = targetDir & "\SafeLock.exe"
If Not fso.FileExists(exePath) Then
    WScript.Echo "[error] not found: " & exePath
    WScript.Quit 1
End If
If iconPath = "" Or Not fso.FileExists(iconPath) Then iconPath = exePath

Sub MakeLink(path)
    Dim lnk
    Set lnk = sh.CreateShortcut(path)
    lnk.TargetPath       = exePath
    lnk.WorkingDirectory = targetDir
    lnk.IconLocation     = iconPath & ",0"
    lnk.Description      = "SafeLock"
    lnk.Save
End Sub

On Error Resume Next
MakeLink desktopLnk
MakeLink startMenuLnk
If Err.Number <> 0 Then
    WScript.Echo "[error] " & Err.Description
    WScript.Quit 1
End If
On Error Goto 0

' Verify, do not assume: CreateShortcut can fail without raising.
missing = ""
If Not fso.FileExists(desktopLnk)   Then missing = missing & desktopLnk & " "
If Not fso.FileExists(startMenuLnk) Then missing = missing & startMenuLnk & " "
If missing <> "" Then
    WScript.Echo "[error] not created: " & missing
    WScript.Quit 1
End If

WScript.Echo "        " & desktopLnk
WScript.Echo "        " & startMenuLnk
WScript.Quit 0
