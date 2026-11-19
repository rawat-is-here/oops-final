' R-CHER Silent Launcher (Launches R-CHER with zero console window)
Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
strDir = fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = strDir

strVenvPythonw = strDir & "\.venv\Scripts\pythonw.exe"
strSysPythonw = "pythonw.exe"

If fso.FileExists(strVenvPythonw) Then
    WshShell.Run """" & strVenvPythonw & """ main.py", 0, False
Else
    WshShell.Run """" & strSysPythonw & """ main.py", 0, False
End If
