# Project Anarchy: one-step setup for Windows. In PowerShell:
#   irm https://raw.githubusercontent.com/Akshar-Tamhankar/horizon/main/project-anarchy/setup.ps1 | iex
# Installs the official Horizon launcher (github.com/horizon-rust/horizon), checks it against the
# release's own checksums, and adds the "Project Anarchy" profile. You sign in yourself in the launcher.
& {
  $ErrorActionPreference = 'Stop'
  $ProgressPreference = 'SilentlyContinue'
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
  $packUrl = 'https://github.com/Akshar-Tamhankar/horizon/releases/download/project-anarchy-1.1.0/Project-Anarchy.mrpack'
  $packSha = 'da8561ebb6d87dac4a2ce0815719d188f7a2a8109021ba0bac05bb785676220f'
  $raw = 'https://raw.githubusercontent.com/Akshar-Tamhankar/horizon/main/project-anarchy'
  $launcher = Join-Path $env:LOCALAPPDATA 'Programs\Horizon Launcher\horizon-launcher.exe'
  $tmp = Join-Path ([IO.Path]::GetTempPath()) ('anarchy-' + [guid]::NewGuid())
  New-Item -ItemType Directory $tmp | Out-Null

  # Runs a program, waits for it (not for programs it starts, as -Wait would), and returns its output.
  # The launcher is a window program, so "&" wouldn't wait.
  function Run($exe, $arguments) {
    $out = Join-Path $tmp 'out.txt'
    $p = Start-Process -FilePath $exe -ArgumentList $arguments -PassThru -WindowStyle Hidden -RedirectStandardOutput $out
    $null = $p.Handle   # without it, ExitCode stays empty
    $p.WaitForExit()
    if ($p.ExitCode -ne 0) { throw "$(Split-Path $exe -Leaf) $arguments failed ($($p.ExitCode))" }
    Get-Content $out -Raw
  }

  try {
    if (Test-Path $launcher) {
      Write-Host "`n1/3 Horizon is already installed (it updates itself)"
    } else {
      Write-Host "`n1/3 Downloading the official Horizon launcher (about 100 MB)"
      $name = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'horizon-launcher-setup-arm64.exe' } else { 'horizon-launcher-setup.exe' }
      $releases = Invoke-RestMethod 'https://api.github.com/repos/horizon-rust/horizon/releases?per_page=100'
      $release = $releases | Where-Object { $_.tag_name -like 'launcher@*' -and $_.assets.name -contains $name } | Select-Object -First 1
      if (-not $release) { throw 'no launcher download found' }
      $setup = Join-Path $tmp $name
      $sums = Join-Path $tmp 'SHA256SUMS'
      Invoke-WebRequest -UseBasicParsing ($release.assets | Where-Object name -eq $name).browser_download_url -OutFile $setup
      Invoke-WebRequest -UseBasicParsing ($release.assets | Where-Object name -eq 'SHA256SUMS').browser_download_url -OutFile $sums
      $line = Get-Content $sums | Where-Object { ($_ -split '\s+\*?')[1] -eq $name }
      if (-not $line -or (Get-FileHash $setup -Algorithm SHA256).Hash -ne ($line -split '\s+')[0]) { throw "the launcher didn't match its checksum" }
      Run $setup 'setup --quiet --desktop-shortcut' | Out-Null
      if (-not (Test-Path $launcher)) { throw "the launcher isn't where it should be" }
    }

    if ((Run $launcher 'instance list') -match '\(project-anarchy\)') {
      Write-Host "`n2/3 The Project Anarchy profile is already there"
    } else {
      Write-Host "`n2/3 Adding the Project Anarchy profile (about 40 MB)"
      $pack = Join-Path $tmp 'Project-Anarchy.mrpack'
      Invoke-WebRequest -UseBasicParsing $packUrl -OutFile $pack
      if ((Get-FileHash $pack -Algorithm SHA256).Hash -ne $packSha) { throw "the pack didn't match its checksum" }
      Run $launcher "instance import `"$pack`"" | Out-Null
    }
    Run $launcher 'instance select project-anarchy' | Out-Null

    # Horizon runs update.ps1 before each start of this profile, so changes to the pack arrive on Play.
    try {
      # Assigned first: in Windows PowerShell, ConvertFrom-Json passes a list on as one object.
      $instances = Run $launcher 'instance --json list' | ConvertFrom-Json
      $dir = ($instances | Where-Object { $_.id -eq 'project-anarchy' }).home
      $own = Join-Path $dir '.anarchy'
      New-Item -ItemType Directory -Force $own | Out-Null
      $update = Join-Path $own 'update.ps1'
      Invoke-WebRequest -UseBasicParsing "$raw/update.ps1" -OutFile $update
      Run $launcher 'instance launch project-anarchy --pre-launch "powershell -NoProfile -ExecutionPolicy Bypass -File \"%INST_DIR%\.anarchy\update.ps1\" -Game \"%INST_DIR%\" & exit /b 0"' | Out-Null
      Write-Host (Run 'powershell.exe' "-NoProfile -ExecutionPolicy Bypass -File `"$update`" -Game `"$dir`"")
    } catch {
      Write-Host 'Automatic pack updates could not be turned on. The pack still works; run this again later to retry.' -ForegroundColor Yellow
    }

    Write-Host "`n3/3 Done. In Horizon: sign in with Microsoft, press Play, then Multiplayer > Project Anarchy."
    Start-Process $launcher
  } catch {
    Write-Host "`nSetup stopped: $_" -ForegroundColor Red
    Write-Host 'Install by hand instead: https://github.com/Akshar-Tamhankar/horizon/tree/main/project-anarchy'
  } finally {
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
  }
}
