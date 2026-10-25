# Creates the desktop shortcut. ASCII-only source so encoding never matters:
# the Chinese shortcut name is assembled from Unicode code points.
$ErrorActionPreference = "Stop"
$proj = Split-Path -Parent $PSScriptRoot

$desktop = [Environment]::GetFolderPath("Desktop")
$name = -join ([char]0x94F6, [char]0x884C, [char]0x4ECE, [char]0x4E1A, [char]0x5907, [char]0x8003, [char]0x901A)
$lnkPath = Join-Path $desktop ($name + ".lnk")

$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut($lnkPath)
$sc.TargetPath = Join-Path $proj "start_ccbp.bat"
$sc.WorkingDirectory = $proj
$sc.Description = "Bank exam prep - start local app and open browser"
$ico = Join-Path $proj "bank_prep.ico"
if (Test-Path $ico) { $sc.IconLocation = "$ico,0" }
$sc.Save()

Write-Output ("created: " + $lnkPath)
