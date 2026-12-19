#Requires -Version 5.1
<#
.SYNOPSIS
    Wires drews-science-skills into an agent tool or a project. Core files are linked, not duplicated.
.PARAMETER Target
    antigravity, claude-code, opencode, or project.
.PARAMETER Dest
    Destination root. Defaults per tool. Required for project (the project directory).
.PARAMETER Mode
    link (default): symbolic links, then junctions for folders, then copy as a last resort. copy: always copy.
.PARAMETER DryRun
    Print the planned actions without changing anything.
.EXAMPLE
    .\adapters\install.ps1 -Target claude-code -DryRun
.EXAMPLE
    .\adapters\install.ps1 -Target project -Dest '<path-to-project-repo>'
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('antigravity', 'claude-code', 'opencode', 'project')]
    [string]$Target,

    [string]$Dest,

    [ValidateSet('link', 'copy')]
    [string]$Mode = 'link',

    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'

$HomeDir = $env:USERPROFILE
$AdapterDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $AdapterDir
$CoreAgents = Join-Path $RepoRoot 'AGENTS.md'
$CoreSkills = Join-Path $RepoRoot 'skills'
$AntigravityPlugin = Join-Path (Join-Path $AdapterDir 'antigravity') 'plugin.json'

switch ($Target) {
    'antigravity' { $DefaultDest = Join-Path $HomeDir '.gemini\config\plugins\drews-science-skills' }
    'claude-code' { $DefaultDest = Join-Path $HomeDir '.claude' }
    'opencode'    { $DefaultDest = Join-Path $HomeDir '.config\opencode' }
    default       { $DefaultDest = $null }
}

if (-not $Dest) { $Dest = $DefaultDest }
if (-not $Dest) { throw '-Dest is required for -Target project (path to the project repository).' }
$Dest = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Dest)

if ($Target -eq 'project' -and -not (Test-Path -LiteralPath $Dest -PathType Container)) {
    throw "Project directory not found: $Dest"
}

function Get-PlanEntry {
    param([string]$Link, [string]$Source)
    [pscustomobject]@{ Link = $Link; Source = $Source }
}

function Get-SkillPlan {
    param([string]$BaseDir)
    $skills = @()
    if (Test-Path -LiteralPath $CoreSkills -PathType Container) {
        $skills = @(Get-ChildItem -LiteralPath $CoreSkills -Directory |
            Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') })
    }
    if ($skills.Count -eq 0) {
        Write-Host "[skip] no skills (folders containing SKILL.md) found under $CoreSkills"
    }
    foreach ($skill in $skills) {
        Get-PlanEntry -Link (Join-Path $BaseDir $skill.Name) -Source $skill.FullName
    }
}

function Invoke-PlanEntry {
    param([string]$Link, [string]$Source)

    if (-not (Test-Path -LiteralPath $Source)) {
        Write-Host "[skip] source does not exist yet: $Source"
        return
    }

    $SourceFull = [System.IO.Path]::GetFullPath($Source).TrimEnd('\')
    $IsDir = Test-Path -LiteralPath $Source -PathType Container

    $Existing = Get-Item -LiteralPath $Link -Force -ErrorAction SilentlyContinue
    if ($Existing) {
        if ($Existing.LinkType) {
            $LinkedTo = [string](@($Existing.Target)[0])
            if ($LinkedTo.TrimEnd('\') -ieq $SourceFull) {
                Write-Host "[ok]   already linked: $Link"
            } else {
                Write-Host "[warn] $Link points to a different target ($LinkedTo); left unchanged"
            }
        } else {
            Write-Host "[warn] $Link already exists and is not a link; left unchanged"
        }
        return
    }

    if ($DryRun) {
        Write-Host "[dry-run] $Mode : $Link -> $SourceFull"
        return
    }

    $Parent = Split-Path -Parent $Link
    if (-not (Test-Path -LiteralPath $Parent)) {
        New-Item -ItemType Directory -Path $Parent -Force | Out-Null
    }

    if ($Mode -eq 'copy') {
        Copy-Item -LiteralPath $SourceFull -Destination $Link -Recurse
        Write-Host "[copy] $Link (a copy does not follow later source changes; delete it and re-run to refresh)"
        return
    }

    try {
        New-Item -ItemType SymbolicLink -Path $Link -Target $SourceFull | Out-Null
        Write-Host "[link] symlink: $Link -> $SourceFull"
        return
    } catch {
        Write-Host "[info] symbolic link not permitted for $Link (enable Developer Mode or run elevated for live links)"
    }

    if ($IsDir) {
        try {
            New-Item -ItemType Junction -Path $Link -Target $SourceFull | Out-Null
            Write-Host "[link] junction: $Link -> $SourceFull"
            return
        } catch {
            Write-Host "[info] junction could not be created for $Link"
        }
    }

    Copy-Item -LiteralPath $SourceFull -Destination $Link -Recurse
    Write-Host "[fallback] copied instead of linked: $Link (live updates disabled; delete it and re-run after enabling links)"
}

$Plan = @()
switch ($Target) {
    'antigravity' {
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'rules\AGENTS.md') -Source $CoreAgents
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'skills') -Source $CoreSkills
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'plugin.json') -Source $AntigravityPlugin
    }
    'claude-code' {
        $Plan += @(Get-SkillPlan -BaseDir (Join-Path $Dest 'skills'))
    }
    'opencode' {
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'AGENTS.md') -Source $CoreAgents
        $Plan += @(Get-SkillPlan -BaseDir (Join-Path $Dest 'skills'))
    }
    'project' {
        $Plan += Get-PlanEntry -Link (Join-Path $Dest '.agents\drews-science-skills\AGENTS.md') -Source $CoreAgents
        $Plan += @(Get-SkillPlan -BaseDir (Join-Path $Dest '.agents\skills'))
    }
}

Write-Host "Target: $Target | Mode: $Mode | Dest: $Dest | DryRun: $DryRun"

foreach ($Entry in $Plan) {
    Invoke-PlanEntry -Link $Entry.Link -Source $Entry.Source
}

if ($Target -eq 'project' -and -not $DryRun) {
    Write-Host 'Note: links under .agents\ are local wiring. Add .agents/ to .git/info/exclude to keep them untracked.'
}

Write-Host 'Done.'
exit 0
