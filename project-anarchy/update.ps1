# Keeps the Project Anarchy pack current on Windows. Horizon runs it before each start of the profile
# (the instance's pre-launch command, set by setup.ps1), in the game folder.
#
# It reads pack/pack.txt from github.com/Akshar-Tamhankar/horizon and downloads only what changed.
# It can only write sandboxed mods, resource packs and shaders: no programs, no settings, no files of
# yours. Every file is checked against its SHA-256. If anything goes wrong it changes nothing and
# the game starts with the pack it has.
param([string]$Game = (Get-Location).Path)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$manifest = if ($env:ANARCHY_MANIFEST_URL) { $env:ANARCHY_MANIFEST_URL } else { 'https://raw.githubusercontent.com/Akshar-Tamhankar/horizon/main/project-anarchy/pack/pack.txt' }
$files = if ($env:ANARCHY_FILES_URL) { $env:ANARCHY_FILES_URL } else { 'https://github.com/Akshar-Tamhankar/horizon/releases/download/project-anarchy-files' }
$allowed = '^(horizon-mods/[a-z0-9_]+\.hmod|resourcepacks/[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*\.zip|shaderpacks/[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*\.hshader)\z'
$deadline = (Get-Date).AddSeconds(180)   # a slow download goes on at the next start
$utf8 = New-Object Text.UTF8Encoding $false

function Sha($path) { if (Test-Path -LiteralPath $path -PathType Leaf) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() } else { '' } }
# path -> hash, in the list's order; stops on an entry it may not have.
function Read-List($path) {
  $list = [ordered]@{}
  foreach ($line in [IO.File]::ReadAllLines($path)) {
    if ($line -cnotmatch '^file ') { continue }
    $parts = $line.Split(' ')
    if ($parts.Count -ne 3 -or $parts[1] -cnotmatch '^[0-9a-f]{64}\z' -or $parts[2] -cnotmatch $allowed) { throw 'the update list has an entry it may not have' }
    $list[$parts[2]] = $parts[1]
  }
  $list
}

try {
  $own = Join-Path $Game '.anarchy'
  $staged = Join-Path $own 'files'
  foreach ($dir in $staged, (Join-Path $Game 'horizon-mods'), (Join-Path $Game 'resourcepacks'), (Join-Path $Game 'shaderpacks')) { [IO.Directory]::CreateDirectory($dir) | Out-Null }
  $newPath = Join-Path $own 'new.txt'
  $oldPath = Join-Path $own 'installed.txt'
  try { Invoke-WebRequest -UseBasicParsing $manifest -OutFile $newPath -TimeoutSec 15 } catch { throw "couldn't check for updates" }
  if ((Sha $newPath) -eq (Sha $oldPath)) { Write-Output 'Project Anarchy pack: up to date'; exit 0 }

  # Read all of it before doing anything.
  $lines = [IO.File]::ReadAllLines($newPath)
  if ($lines[0] -cne 'project-anarchy-pack 1' -or $lines[-1] -cne 'end') { throw 'the update list is damaged' }
  $version = ($lines | Where-Object { $_ -cmatch '^version ' } | Select-Object -First 1) -replace '^version ', ''
  $new = Read-List $newPath
  if ($new.Count -eq 0) { throw 'the update list is empty' }
  $old = if (Test-Path -LiteralPath $oldPath) { Read-List $oldPath } else { [ordered]@{} }
  $changed = @($new.Keys | Where-Object { $old[$_] -cne $new[$_] })   # the rest it had already: yours to keep or remove

  foreach ($path in $changed) {
    $hash = $new[$path]
    $save = Join-Path $staged $hash
    if ((Sha (Join-Path $Game $path)) -eq $hash -or (Sha $save) -eq $hash) { continue }
    $left = [int]($deadline - (Get-Date)).TotalSeconds
    if ($left -le 0) { throw 'the update is still downloading' }
    $part = Join-Path $staged 'part'
    try { Invoke-WebRequest -UseBasicParsing "$files/$hash-$(Split-Path $path -Leaf)" -OutFile $part -TimeoutSec $left } catch { throw 'a download failed' }
    if ((Sha $part) -ne $hash) { throw "a download didn't match its checksum" }
    Move-Item -LiteralPath $part -Destination $save -Force
  }

  # Everything is here and checked. A start cut short from here on is finished by the next one.
  $shader = ''; $gone = ''
  $modsPath = Join-Path $Game 'horizon-mods.txt'
  foreach ($path in $changed) {
    $target = Join-Path $Game $path
    if ((Sha $target) -ne $new[$path]) { Move-Item -LiteralPath (Join-Path $staged $new[$path]) -Destination $target -Force }
    if ($path -like 'horizon-mods/*') {
      $id = [IO.Path]::GetFileNameWithoutExtension($path)
      $text = if (Test-Path -LiteralPath $modsPath) { [IO.File]::ReadAllText($modsPath) } else { '' }
      if ($text -cnotmatch "(?m)^mod\.$([regex]::Escape($id)):") { [IO.File]::AppendAllText($modsPath, "mod.${id}:true`n", $utf8) }
    } elseif ($path -like 'shaderpacks/*') { $shader = Split-Path $path -Leaf }
  }
  # What the pack no longer has goes, unless you changed the file.
  foreach ($path in $old.Keys) {
    if ($new.Contains($path)) { continue }
    $target = Join-Path $Game $path
    if ((Sha $target) -eq $old[$path]) { Remove-Item -LiteralPath $target -Force }
    if ($path -like 'shaderpacks/*') { $gone = Split-Path $path -Leaf }
  }
  # A shader replaced by its new version stays picked. Another pick, or none, is left alone.
  $graphics = Join-Path $Game 'horizon-graphics.txt'
  if ($gone -and $shader -and (Test-Path -LiteralPath $graphics)) {
    $text = [IO.File]::ReadAllText($graphics)
    $next = [regex]::Replace($text, "(?m)^pickedShaderPack:$([regex]::Escape($gone))(?=\r?$)", "pickedShaderPack:$shader")
    if ($next -cne $text) { [IO.File]::WriteAllText($graphics, $next, $utf8) }
  }
  Move-Item -LiteralPath $newPath -Destination $oldPath -Force
  Remove-Item -LiteralPath $staged -Recurse -Force
  Write-Output "Project Anarchy pack: updated to $version"
} catch {
  Write-Output "Project Anarchy pack: $($_.Exception.Message); starting with the pack you have"
}
exit 0
