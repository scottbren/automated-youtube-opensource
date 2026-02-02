
$ErrorActionPreference = "Stop"

Write-Host "Downloading FFmpeg..."
$url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
$zipPath = "ffmpeg.zip"
$destPath = "$PWD\ffmpeg"

Invoke-WebRequest -Uri $url -OutFile $zipPath

Write-Host "Extracting..."
Expand-Archive -Path $zipPath -DestinationPath $destPath -Force

$binPath = Get-ChildItem -Path $destPath -Recurse -Filter "ffmpeg.exe" | Select-Object -ExpandProperty DirectoryName -First 1

Write-Host "FFmpeg executable found at: $binPath"
Write-Host "Please update your .env or PATH to include this location, or I will configure the app to use it directly."

Remove-Item $zipPath -Force
Write-Host "Done!"
