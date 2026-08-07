' ============================================================
' CFA 金融宝典 - 无黑窗双击启动器
' 双击此文件即可在后台启动服务器并打开浏览器。
' ============================================================
Option Explicit

Dim WshShell, FSO, ProjectDir, VenvPy, VenvPip, UvicornExe
Dim NeedInstall, NeedSeed, HttpObj, Url, Ready

Set WshShell = WScript.CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")
ProjectDir = FSO.GetParentFolderName(WScript.ScriptFullName)
VenvPy = ProjectDir & "\.venv\Scripts\python.exe"
VenvPip = ProjectDir & "\.venv\Scripts\pip.exe"
UvicornExe = ProjectDir & "\.venv\Scripts\uvicorn.exe"
NeedInstall = False
NeedSeed = False

' 创建虚拟环境
If Not FSO.FileExists(VenvPy) Then
    MsgBox "首次启动：正在创建虚拟环境，请稍候...", vbInformation, "CFA 金融宝典"
    WshShell.Run "cmd /c ""cd /d """ & ProjectDir & """ && python -m venv .venv""", 0, True
    NeedInstall = True
End If

' 检查依赖
If Not FSO.FileExists(UvicornExe) Then
    NeedInstall = True
End If

If NeedInstall Then
    MsgBox "首次启动：正在安装依赖，请稍候（约 1-3 分钟）...", vbInformation, "CFA 金融宝典"
    WshShell.Run "cmd /c ""cd /d """ & ProjectDir & """ && """ & VenvPip & """ install -r requirements.txt""", 0, True
End If

' 生成示例题库
If Not FSO.FileExists(ProjectDir & "\data\questions\level1.jsonl") Then
    NeedSeed = True
End If

If NeedSeed Then
    WshShell.Run "cmd /c ""cd /d """ & ProjectDir & """ && """ & VenvPy & """ ai\seed_mock_data.py""", 0, True
End If

' 在新窗口启动 uvicorn（保留日志窗口，方便停止）
WshShell.Run "cmd /c ""cd /d """ & ProjectDir & """ && call .venv\Scripts\activate.bat && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000""", 1, False

' 等待并轮询健康接口
WScript.Sleep 2500
Ready = False
Set HttpObj = CreateObject("Microsoft.XMLHTTP")
Url = "http://localhost:8000/api/health"
Dim Attempt
For Attempt = 1 To 6
    On Error Resume Next
    HttpObj.Open "GET", Url, False
    HttpObj.Send
    If Err.Number = 0 And HttpObj.Status = 200 Then
        Ready = True
        Exit For
    End If
    On Error GoTo 0
    WScript.Sleep 1000
Next

If Ready Then
    WshShell.Run "http://localhost:8000/launch.html", 3, False
Else
    MsgBox "服务器启动中，请稍后再刷新浏览器。" & vbCrLf & vbCrLf & "访问地址：http://localhost:8000/launch.html", vbExclamation, "CFA 金融宝典"
End If

Set HttpObj = Nothing
Set WshShell = Nothing
Set FSO = Nothing
