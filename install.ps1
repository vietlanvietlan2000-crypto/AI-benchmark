# AI Bench installer (Windows 10/11).
#
#   irm https://raw.githubusercontent.com/vietlanvietlan2000-crypto/AI-benchmark/main/install.ps1 | iex
#
# What it does / Viec no lam:
#   [1/4] check Windows            kiem tra Windows
#   [2/4] choose install folder    chon thu muc cai dat
#   [3/4] download AI Bench        tai ma nguon AI Bench
#   [4/4] install uv + Python + libraries, then start the setup wizard
#         cai uv + Python + thu vien, roi mo trinh cai dat tung buoc
#         (chon runtime LM Studio hoac Ollama, kiem tra phan cung, cai runtime, chon noi luu model, goi y va tai model)
#
# Optional environment variables / Bien moi truong tuy chon:
#   AIBENCH_DIR     install folder (skips the question)
#   AIBENCH_SOURCE  local folder to copy from instead of downloading from GitHub
#   AIBENCH_NO_SETUP=1  do not start the setup wizard
#   AIBENCH_RUNTIME lmstudio | ollama  (skips the runtime question / bo qua cau hoi chon runtime)
#
# This file is kept ASCII-only on purpose: Windows PowerShell 5.1 misreads UTF-8 without BOM.

& {
    $ErrorActionPreference = 'Stop'
    $Repo   = 'vietlanvietlan2000-crypto/AI-benchmark'
    $Branch = 'main'
    $Total  = 4
    $PyOrg  = '3.12.10'   # python.org installer, used only when Smart App Control is on
    $PySuffix = ''; $PyArch = 'amd64'

    function Step($n, $text) { Write-Host ("`n[{0}/{1}] {2}" -f $n, $Total, $text) -ForegroundColor Cyan }
    function Ok($text)   { Write-Host "  [OK] $text" -ForegroundColor Green }
    function Note($text) { Write-Host "       $text" }
    function Warn($text) { Write-Host "  [!]  $text" -ForegroundColor Yellow }
    function Fail($text) { Write-Host "  [X]  $text" -ForegroundColor Red; throw $text }
    function Find-SignedPython {
        # Python from python.org is signed, so Smart App Control lets it run. AIBENCH_PYTHON = path to use instead.
        # Python cua python.org co chu ky so nen Smart App Control cho chay. AIBENCH_PYTHON = duong dan Python muon dung.
        $list = @()
        if ($env:AIBENCH_PYTHON) { $list += $env:AIBENCH_PYTHON.Trim('"') }
        foreach ($v in '312', '313', '311') {
            $list += Join-Path $env:LOCALAPPDATA "Programs\Python\Python$v$PySuffix\python.exe"
            $list += Join-Path $env:ProgramFiles "Python$v$PySuffix\python.exe"
        }
        foreach ($p in $list) {
            if ((Test-Path $p) -and (Get-AuthenticodeSignature $p).Status -eq 'Valid') { return $p }
        }
        return $null
    }

    Write-Host "`n  AI BENCH - installer / trinh cai dat" -ForegroundColor Cyan
    try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    # ---- 1. Windows -------------------------------------------------------------------------
    Step 1 'Checking Windows / Kiem tra Windows'
    if ($env:OS -ne 'Windows_NT') { Fail 'AI Bench needs Windows 10 or 11. / Can Windows 10 hoac 11.' }
    if (-not [Environment]::Is64BitOperatingSystem) { Fail 'A 64-bit Windows is required. / Can Windows 64-bit.' }
    $build = [Environment]::OSVersion.Version.Build
    if ($build -lt 17763) { Fail "Windows build $build is too old (need 1809 or newer). / Windows qua cu." }
    Ok "Windows build $build, 64-bit"

    # ---- 2. Install folder ------------------------------------------------------------------
    Step 2 'Install folder / Thu muc cai dat'
    $default = Join-Path $env:LOCALAPPDATA 'AIBench'
    Get-PSDrive -PSProvider FileSystem | Where-Object { $_.Free } | ForEach-Object {
        Note ("{0}:\  free / con trong {1:N0} GB" -f $_.Name, ($_.Free / 1GB))
    }
    $dir = $env:AIBENCH_DIR
    if (-not $dir) {
        $dir = Read-Host "  ? Folder / Thu muc (Enter = $default)"
        if (-not $dir) { $dir = $default }
    }
    $dir = $dir.Trim('"')
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $dir = (Resolve-Path $dir).Path
    Ok "Install to / Cai vao: $dir"

    # ---- 3. Download ------------------------------------------------------------------------
    Step 3 'Downloading AI Bench / Tai ma nguon AI Bench'
    if ($env:AIBENCH_SOURCE) {
        $src = (Resolve-Path $env:AIBENCH_SOURCE).Path
        Note "Copying from / Chep tu: $src"
    } else {
        $tmp = Join-Path ([IO.Path]::GetTempPath()) ("aibench-" + [Guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Force -Path $tmp | Out-Null
        $zip = Join-Path $tmp 'src.zip'
        $url = "https://github.com/$Repo/archive/refs/heads/$Branch.zip"
        Note $url
        Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
        Note 'Extracting / Dang giai nen...'
        Expand-Archive -Path $zip -DestinationPath $tmp -Force
        $src = (Get-ChildItem -Path $tmp -Directory | Select-Object -First 1).FullName
    }
    # Copy over the program files. Your results/ and invoice output stay untouched (they are not in the repo).
    # Chep de len file chuong trinh. Thu muc results/ va ket qua hoa don cua ban duoc giu nguyen.
    robocopy $src $dir /E /NFL /NDL /NJH /NJS /NP /XD .git .venv .claude __pycache__ results | Out-Null
    if ($LASTEXITCODE -ge 8) { Fail "Copy failed (robocopy code $LASTEXITCODE). / Chep file loi." }
    if ($tmp) { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }
    if (-not (Test-Path (Join-Path $dir 'pyproject.toml'))) { Fail 'Download looks incomplete (pyproject.toml missing). / Tai chua du.' }
    Ok 'Source ready / Ma nguon da san sang'

    # ---- 4. uv + Python + libraries ---------------------------------------------------------
    Step 4 'Installing uv, Python and libraries / Cai uv, Python va thu vien'
    $uvBin = Join-Path $env:USERPROFILE '.local\bin'
    if (-not (Get-Command uv -ErrorAction SilentlyContinue) -and (Test-Path (Join-Path $uvBin 'uv.exe'))) { $env:Path = "$uvBin;$env:Path" }
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        Note 'uv is missing, installing it / Chua co uv, dang cai...'
        Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
        $env:Path = "$uvBin;$env:Path"
        if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { Fail 'uv could not be installed. See https://docs.astral.sh/uv/ / Khong cai duoc uv.' }
    }
    Ok ("uv: " + (uv --version))
    # An old uv cannot read the lock file (uv.lock revision 3), so update it. / uv cu khong doc duoc uv.lock -> cap nhat.
    $uvVer = [version]'0.0'
    try { $uvVer = [version](((uv --version) -split ' ')[1] -replace '[^0-9.].*$', '') } catch {}
    if ($uvVer -lt [version]'0.9.0') {
        Note "uv $uvVer is too old, updating / uv qua cu, dang cap nhat..."
        cmd /c "uv self update 2>&1"
        if ($LASTEXITCODE -ne 0) {
            Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
            $env:Path = "$uvBin;$env:Path"
        }
        Ok ("uv: " + (uv --version))
    }
    # Windows 11 Smart App Control blocks the unsigned Python that uv downloads (error 0xc0e90002),
    # so in that case use a Python signed by python.org.
    # Smart App Control chan Python cua uv (loi 0xc0e90002) -> dung Python co chu ky so cua python.org.
    $sac = 0
    try { $sac = [int](Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy' -ErrorAction Stop).VerifiedAndReputablePolicyState } catch {}
    $sysPy = $null
    if (($sac -in @(1, 2)) -or $env:AIBENCH_PYTHON) {
        if ($sac -in @(1, 2)) { Warn 'Smart App Control is on: using the signed Python from python.org. / Smart App Control dang bat: dung Python co chu ky so cua python.org.' }
        $sysPy = Find-SignedPython
        if (-not $sysPy) {
            $url = "https://www.python.org/ftp/python/$PyOrg/python-$PyOrg-$PyArch.exe"
            Note "Installing Python $PyOrg (python.org, only for this user) / Dang cai Python $PyOrg cua python.org: $url"
            $exe = Join-Path ([IO.Path]::GetTempPath()) "python-$PyOrg-$PyArch.exe"
            $oldProgress = $ProgressPreference; $ProgressPreference = 'SilentlyContinue'
            Invoke-WebRequest -Uri $url -OutFile $exe -UseBasicParsing
            $ProgressPreference = $oldProgress
            if ((Get-AuthenticodeSignature $exe).Status -ne 'Valid') { Fail 'The Python installer has no valid signature. / File cai Python khong co chu ky hop le.' }
            $proc = Start-Process -FilePath $exe -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=0', 'Include_launcher=0', 'Include_test=0', 'Include_doc=0', 'Shortcuts=0' -Wait -PassThru
            Remove-Item $exe -Force -ErrorAction SilentlyContinue
            if ($proc.ExitCode -ne 0) { Fail "Python installer failed (code $($proc.ExitCode)). / Cai Python loi." }
            $sysPy = Find-SignedPython
            if (-not $sysPy) { Fail 'Python was installed but cannot be found. / Da cai Python nhung khong tim thay.' }
        }
        $sysVer = & $sysPy -c "import sys; print('%d.%d' % sys.version_info[:2])"
        Ok "Python $sysVer (python.org): $sysPy"
        # Remember it for run.bat and later updates. / Ghi lai de run.bat va cac lan cap nhat sau dung dung Python nay.
        Set-Content -Path (Join-Path $dir '.python-version') -Value $sysVer -Encoding ascii
        Set-Content -Path (Join-Path $dir 'uv.toml') -Value @('python-preference = "only-system"', 'python-downloads = "never"') -Encoding ascii
    } else {
        Remove-Item (Join-Path $dir 'uv.toml') -Force -ErrorAction SilentlyContinue
    }
    Note 'Downloading Python and libraries (1-3 minutes) / Dang tai Python va thu vien (1-3 phut)...'
    # Slow or unstable network: longer timeout and up to 3 tries. / Mang cham: cho lau hon, thu toi da 3 lan.
    $env:UV_HTTP_TIMEOUT = '300'
    $pyArgs = @(); if ($sysPy) { $pyArgs = @('--python', $sysPy) }
    $synced = $false
    foreach ($try in 1..3) {
        uv sync --directory $dir @pyArgs
        if ($LASTEXITCODE -eq 0) { $synced = $true; break }
        if ($try -lt 3) { Note "uv sync failed, retrying ($try/3) / Cai thu vien loi, dang thu lai..."; Start-Sleep -Seconds 5 }
    }
    if (-not $synced) { Fail 'uv sync failed - the real reason is in the uv lines above. / Cai thu vien loi - nguyen nhan nam o cac dong bao loi cua uv phia tren.' }
    Ok 'Python and libraries installed / Da cai Python va thu vien'
    if ($sysPy) {
        # Smart App Control may also block library DLLs: check they load. / Kiem tra thu vien nap duoc (SAC co the chan ca DLL).
        uv run --directory $dir --no-sync python -c "import numpy, onnxruntime, pypdfium2, lxml.etree"
        if ($LASTEXITCODE -ne 0) { Fail 'Smart App Control blocked some library files. Turn it off (Windows Security > App & browser control > Smart App Control > Off), then run the installer again. / Smart App Control chan mot so file thu vien: tat no di roi chay lai trinh cai dat.' }
    }
    if ($env:AIBENCH_NO_SETUP -ne '1') {
        $setupArgs = @('run', '--directory', $dir, 'python', '-m', 'aibench', 'setup')
        if ($env:AIBENCH_RUNTIME -in @('lmstudio', 'ollama')) { $setupArgs += @('--runtime', $env:AIBENCH_RUNTIME) }
        & uv @setupArgs
    }

    Write-Host "`n  Done / Xong.  Start / Mo ung dung:  $dir\run.bat`n" -ForegroundColor Green
}
