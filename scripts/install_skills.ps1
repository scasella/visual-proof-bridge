# Portable one-command Windows PowerShell installer for the 5 canonical Visual Proof Bridge skills.
# Copies bundled skills into $HOME\.agents\skills\ and links (via NTFS junction, falling back to copy)
# into Antigravity (.gemini\config\skills), Codex CLI (.codex\skills), and Claude Code (.claude\skills).

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot  = Split-Path -Parent $ScriptDir
$SrcSkills = Join-Path $RepoRoot "skills"

$Skills = @(
  "check-this-code",
  "astra-math-compiler",
  "think-deeper-reframe",
  "visual-witness-rig",
  "visual-math-rl-ratchet"
)

$UserHome = $env:USERPROFILE
if (-not $UserHome) { $UserHome = $HOME }

$AgentDir  = Join-Path $UserHome ".agents\skills"
$Targets   = @(
  (Join-Path $UserHome ".gemini\config\skills"),
  (Join-Path $UserHome ".codex\skills"),
  (Join-Path $UserHome ".claude\skills")
)

New-Item -ItemType Directory -Force -Path $AgentDir | Out-Null
foreach ($t in $Targets) {
  New-Item -ItemType Directory -Force -Path $t | Out-Null
}

foreach ($s in $Skills) {
  $SrcPath = Join-Path $SrcSkills $s
  if (-not (Test-Path (Join-Path $SrcPath "SKILL.md"))) {
    Write-Error "Missing bundled skill: $SrcPath\SKILL.md"
    exit 1
  }

  $DstCanonical = Join-Path $AgentDir $s
  if (Test-Path $DstCanonical) {
    Remove-Item -Recurse -Force $DstCanonical
  }
  Copy-Item -Recurse -Force $SrcPath $DstCanonical
  Get-ChildItem -Path $DstCanonical -Directory -Filter "__pycache__" -Recurse -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

  foreach ($t in $Targets) {
    $LinkPath = Join-Path $t $s
    if (Test-Path $LinkPath) {
      # Handle both junctions/symlinks and existing real directories cleanly
      $item = Get-Item -Force $LinkPath
      if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        [IO.Directory]::Delete($LinkPath, $false)
      } else {
        Remove-Item -Recurse -Force $LinkPath
      }
    }
    try {
      New-Item -ItemType Junction -Path $LinkPath -Target $DstCanonical | Out-Null
    } catch {
      Copy-Item -Recurse -Force $DstCanonical $LinkPath
    }
  }
}

Write-Host "Installed and linked 5 skills into $AgentDir, .gemini\config\skills, .codex\skills, and .claude\skills."
