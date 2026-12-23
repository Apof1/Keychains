' Köprüyü konsol penceresi olmadan başlatır. Windows açılışında otomatik çalışması için
' bu dosyanın kısayolunu shell:startup klasörüne koy.
Set sh = CreateObject("WScript.Shell")
dir = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
sh.Run "pyw """ & dir & "\media_bridge.py""", 0, False
