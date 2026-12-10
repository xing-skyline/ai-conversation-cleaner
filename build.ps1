param(
    [string]$Python = 'python',
    [string]$OutputDir = '',
    [string]$ExeName = 'AI会话清理器.exe',
    [string]$EmbedZip = '',
    [switch]$SkipTests
)

$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (-not $SkipTests) {
        & $Python -m unittest discover -s tests -q
        if ($LASTEXITCODE -ne 0) { throw 'Tests failed.' }
    }

    $pyInfo = & $Python -c "import sys; v=sys.version_info; print(f'{v.major}.{v.minor}.{v.micro} {v.major}{v.minor}')"
    if ($LASTEXITCODE -ne 0) { throw 'Failed to query Python version.' }
    $parts = $pyInfo.Trim().Split(' ')
    $pyVersion = $parts[0]
    $pyShort = $parts[1]

    if (-not $OutputDir) {
        $OutputDir = Join-Path $PSScriptRoot 'dist\AI会话清理器'
    }

    $buildDir = Join-Path $PSScriptRoot 'build'
    $cacheDir = Join-Path $buildDir 'cache'
    New-Item -ItemType Directory -Path $cacheDir -Force | Out-Null

    if (-not $EmbedZip) {
        $EmbedZip = Join-Path $cacheDir "python-$pyVersion-embed-amd64.zip"
    }
    if (-not (Test-Path -LiteralPath $EmbedZip -PathType Leaf)) {
        $url = "https://www.python.org/ftp/python/$pyVersion/python-$pyVersion-embed-amd64.zip"
        Write-Host "Downloading Python embeddable runtime: $url"
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -Uri $url -OutFile $EmbedZip -UseBasicParsing
    }

    $gccCmd = Get-Command gcc.exe -ErrorAction SilentlyContinue
    $windresCmd = Get-Command windres.exe -ErrorAction SilentlyContinue
    if (-not $gccCmd -or -not $windresCmd) {
        throw 'gcc.exe and windres.exe (MinGW-w64) are required to build the portable launcher.'
    }

    if (Test-Path -LiteralPath $OutputDir) {
        Remove-Item -LiteralPath $OutputDir -Recurse -Force
    }
    $runtimeDir = Join-Path $OutputDir 'runtime'
    $appDir = Join-Path $OutputDir 'app'
    New-Item -ItemType Directory -Path $runtimeDir, $appDir -Force | Out-Null

    Expand-Archive -LiteralPath $EmbedZip -DestinationPath $runtimeDir -Force

    $pthFile = Join-Path $runtimeDir "python$pyShort._pth"
    $pthContent = "python$pyShort.zip`r`n.`r`n..\app`r`n"
    [System.IO.File]::WriteAllText($pthFile, $pthContent, [System.Text.UTF8Encoding]::new($false))

    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'run.py') -Destination (Join-Path $appDir 'run.py') -Force
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'web') -Destination (Join-Path $appDir 'web') -Recurse -Force
    $cleanerDest = Join-Path $appDir 'cleaner'
    New-Item -ItemType Directory -Path $cleanerDest -Force | Out-Null
    Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'cleaner') -File |
        Where-Object { $_.Extension -ne '.pyc' } |
        ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $cleanerDest $_.Name) -Force }

    $resObj = Join-Path $buildDir 'launcher.res.o'
    $tmpExe = Join-Path $buildDir 'launcher.exe'
    Push-Location (Join-Path $PSScriptRoot 'tools')
    try {
        & $windresCmd.Source 'launcher.rc' -O coff -o $resObj
        if ($LASTEXITCODE -ne 0) { throw 'windres failed.' }
        & $gccCmd.Source 'launcher.c' $resObj -o $tmpExe -municode -mwindows -O2 -s -static-libgcc
        if ($LASTEXITCODE -ne 0) { throw 'gcc failed.' }
    }
    finally {
        Pop-Location
    }
    Copy-Item -LiteralPath $tmpExe -Destination (Join-Path $OutputDir $ExeName) -Force

    $asciiEnc = [System.Text.UTF8Encoding]::new($false)
    $fallbackCmd = "@echo off`r`nstart `"`" `"%~dp0runtime\pythonw.exe`" -I -s `"%~dp0app\run.py`" %*`r`n"
    [System.IO.File]::WriteAllText((Join-Path $OutputDir '免EXE启动.cmd'), $fallbackCmd, $asciiEnc)

    $diagCmd = "@echo off`r`nchcp 65001 >nul`r`n`"%~dp0runtime\python.exe`" -I -s `"%~dp0app\run.py`" %*`r`nif errorlevel 1 pause`r`n"
    [System.IO.File]::WriteAllText((Join-Path $OutputDir '诊断启动.cmd'), $diagCmd, $asciiEnc)

    foreach ($doc in @('LICENSE', 'README.zh-CN.md', 'THIRD_PARTY_NOTICES.md')) {
        $src = Join-Path $PSScriptRoot $doc
        if (Test-Path -LiteralPath $src -PathType Leaf) {
            Copy-Item -LiteralPath $src -Destination (Join-Path $OutputDir $doc) -Force
        }
    }

    Get-Item -LiteralPath (Join-Path $OutputDir $ExeName) | Select-Object FullName, Length
}
finally {
    Pop-Location
}
