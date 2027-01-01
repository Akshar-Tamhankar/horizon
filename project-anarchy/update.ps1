# Keeps the Project Anarchy pack current on Windows. Horizon runs it before each start of the profile
# (the instance's pre-launch command, set by setup.ps1), in the game folder.
#
# It reads pack/pack.txt from github.com/Akshar-Tamhankar/horizon and downloads only what changed.
# It can only write sandboxed mods, resource packs and shaders: no programs, no files of yours. The one
# setting it touches is the list of resource packs in options.txt: a pack that is new to you is switched on
# there, once. Every file is checked against its SHA-256. If anything goes wrong it changes nothing and
# the game starts with the pack it has.
#
# A "link" line in pack.txt is a resource pack that comes from its author's page on Modrinth, and nowhere else.
param([string]$Game = (Get-Location).Path)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$manifest = if ($env:ANARCHY_MANIFEST_URL) { $env:ANARCHY_MANIFEST_URL } else { 'https://raw.githubusercontent.com/Akshar-Tamhankar/horizon/main/project-anarchy/pack/pack.txt' }
$files = if ($env:ANARCHY_FILES_URL) { $env:ANARCHY_FILES_URL } else { 'https://github.com/Akshar-Tamhankar/horizon/releases/download/project-anarchy-files' }
$allowed = '^(horizon-mods/[a-z0-9_]+\.hmod|resourcepacks/[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*\.zip|shaderpacks/[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*\.hshader)\z'
$cdn = 'https://cdn.modrinth.com'
$linkPaths = '^resourcepacks/[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*\.zip\z'
$linkUrls = '^https://cdn\.modrinth\.com/data/[A-Za-z0-9]+/versions/[A-Za-z0-9]+/[A-Za-z0-9._%+-]+\z'
$deadline = (Get-Date).AddSeconds(180)   # a slow download goes on at the next start
$utf8 = New-Object Text.UTF8Encoding $false

function Sha($path) { if (Test-Path -LiteralPath $path -PathType Leaf) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() } else { '' } }
# path -> hash of the file lines or the link lines, in the list's order; stops on an entry it may not have.
# Fills $urls with where each link is.
$urls = @{}
function Read-List($path, $kind) {
  $list = [ordered]@{}
  foreach ($line in [IO.File]::ReadAllLines($path)) {
    if (-not $line.StartsWith("$kind ", [StringComparison]::Ordinal)) { continue }
    $parts = $line.Split(' ')
    $good = if ($kind -ceq 'link') { $parts.Count -eq 4 -and $parts[2] -cmatch $linkPaths -and $parts[3] -cmatch $linkUrls } else { $parts.Count -eq 3 -and $parts[2] -cmatch $allowed }
    if (-not $good -or $parts[1] -cnotmatch '^[0-9a-f]{64}\z') { throw 'the update list has an entry it may not have' }
    $list[$parts[2]] = $parts[1]
    if ($kind -ceq 'link') { $urls[$parts[2]] = $parts[3] }
  }
  $list
}
# Switches a resource pack on in options.txt: just above the server's own, so under any pack of yours.
function Switch-On($name) {
  $options = Join-Path $Game 'options.txt'
  if (-not (Test-Path -LiteralPath $options)) { return }   # the game writes it at its first start; the setup's profile has it
  $text = [IO.File]::ReadAllText($options)
  $entry = '"file/' + $name + '"'
  $own = '"file/ProjectAnarchy.zip"'
  $line = [regex]::Match($text, '(?m)^resourcePacks:\[.*\](?=\r?$)')
  if (-not $line.Success) {
    if ($text -and -not $text.EndsWith("`n")) { $text += "`n" }
    [IO.File]::WriteAllText($options, $text + 'resourcePacks:["vanilla",' + $entry + "]`n", $utf8)
    return
  }
  $list = $line.Value
  if ($list.Contains($entry)) { return }
  if ($list.Contains($own)) { $at = $list.IndexOf($own, [StringComparison]::Ordinal) + $own.Length; $list = $list.Insert($at, ",$entry") }
  elseif ($list -ceq 'resourcePacks:[]') { $list = 'resourcePacks:["vanilla",' + $entry + ']' }
  else { $list = $list.Substring(0, $list.Length - 1) + ",$entry]" }
  [IO.File]::WriteAllText($options, $text.Substring(0, $line.Index) + $list + $text.Substring($line.Index + $line.Length), $utf8)
}

try {
  $own = Join-Path $Game '.anarchy'
  $staged = Join-Path $own 'files'
  foreach ($dir in $staged, (Join-Path $Game 'horizon-mods'), (Join-Path $Game 'resourcepacks'), (Join-Path $Game 'shaderpacks')) { [IO.Directory]::CreateDirectory($dir) | Out-Null }
  $newPath = Join-Path $own 'new.txt'
  $oldPath = Join-Path $own 'installed.txt'
  $linksPath = Join-Path $own 'links.txt'   # the link lines dealt with so far: updaters from before they existed skip them
  $switchPath = Join-Path $own 'switch-on.txt'
  try { Invoke-WebRequest -UseBasicParsing $manifest -OutFile $newPath -TimeoutSec 15 } catch { throw "couldn't check for updates" }
  $links = @([IO.File]::ReadAllLines($newPath) | Where-Object { $_ -cmatch '^link ' })
  $linksDone = if (Test-Path -LiteralPath $linksPath) { @([IO.File]::ReadAllLines($linksPath)) } else { @() }
  if ((Sha $newPath) -eq (Sha $oldPath) -and ($links -join "`n") -ceq ($linksDone -join "`n")) { Write-Output 'Project Anarchy pack: up to date'; exit 0 }

  # Read all of it before doing anything.
  $lines = [IO.File]::ReadAllLines($newPath)
  if ($lines[0] -cne 'project-anarchy-pack 1' -or $lines[-1] -cne 'end') { throw 'the update list is damaged' }
  $version = ($lines | Where-Object { $_ -cmatch '^version ' } | Select-Object -First 1) -replace '^version ', ''
  $new = Read-List $newPath 'file'
  if ($new.Count -eq 0) { throw 'the update list is empty' }
  $newLinks = Read-List $newPath 'link'
  $old = if (Test-Path -LiteralPath $oldPath) { Read-List $oldPath 'file' } else { [ordered]@{} }
  $oldLinks = if (Test-Path -LiteralPath $linksPath) { Read-List $linksPath 'link' } else { [ordered]@{} }
  $changed = @($new.Keys | Where-Object { $old[$_] -cne $new[$_] }) + @($newLinks.Keys | Where-Object { $oldLinks[$_] -cne $newLinks[$_] })   # the rest it had already: yours to keep or remove
  foreach ($path in $newLinks.Keys) { $new[$path] = $newLinks[$path] }

  foreach ($path in $changed) {
    $hash = $new[$path]
    $save = Join-Path $staged $hash
    if ((Sha (Join-Path $Game $path)) -eq $hash -or (Sha $save) -eq $hash) { continue }
    $left = [int]($deadline - (Get-Date)).TotalSeconds
    if ($left -le 0) { throw 'the update is still downloading' }
    $part = Join-Path $staged 'part'
    $url = "$files/$hash-$(Split-Path $path -Leaf)"
    if ($newLinks.Contains($path)) { $url = $urls[$path]; if ($env:ANARCHY_CDN_URL) { $url = $env:ANARCHY_CDN_URL + $url.Substring($cdn.Length) } }
    try { Invoke-WebRequest -UseBasicParsing $url -OutFile $part -TimeoutSec $left } catch { throw 'a download failed' }
    if ((Sha $part) -ne $hash) { throw "a download didn't match its checksum" }
    Move-Item -LiteralPath $part -Destination $save -Force
  }

  # Everything is here and checked. A start cut short from here on is finished by the next one.
  # Resource packs you never had are noted first, then switched on once they are in place.
  $switch = if (Test-Path -LiteralPath $switchPath) { @([IO.File]::ReadAllLines($switchPath)) } else { @() }
  foreach ($path in $changed) {
    if ($path -like 'resourcepacks/*' -and -not (Test-Path -LiteralPath (Join-Path $Game $path)) -and -not $old.Contains($path) -and -not $oldLinks.Contains($path)) { $switch += Split-Path $path -Leaf }
  }
  if ($switch.Count) { [IO.File]::WriteAllLines($switchPath, [string[]]$switch, $utf8) }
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
  foreach ($name in $switch) { if ("resourcepacks/$name" -cmatch $linkPaths) { Switch-On $name } }
  # What the pack no longer has goes, unless you changed the file.
  foreach ($path in $oldLinks.Keys) { if (-not $old.Contains($path)) { $old[$path] = $oldLinks[$path] } }
  foreach ($path in @($old.Keys)) {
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
  [IO.File]::WriteAllLines($linksPath, [string[]]$links, $utf8)
  Move-Item -LiteralPath $newPath -Destination $oldPath -Force
  if (Test-Path -LiteralPath $switchPath) { Remove-Item -LiteralPath $switchPath -Force }
  Remove-Item -LiteralPath $staged -Recurse -Force
  Write-Output "Project Anarchy pack: updated to $version"
} catch {
  Write-Output "Project Anarchy pack: $($_.Exception.Message); starting with the pack you have"
}
exit 0
