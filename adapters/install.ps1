#Requires -Version 5.1
<#
.SYNOPSIS
    Wires drews-science-skills into a user-level agent tool. Core files are linked, not duplicated.
.PARAMETER Target
    antigravity, claude-code, or opencode. The project target was removed in v0.2.0 (ADR-0007).
.PARAMETER Dest
    Destination root. Defaults per tool.
.PARAMETER Mode
    link (default): symbolic links, then junctions for folders, then copy as a last resort. copy: always copy.
.PARAMETER DryRun
    Print the planned actions without changing anything.
.PARAMETER CheckDomainSkills
    Report whether the promote_to_user_level domain skills are present at user level.
.PARAMETER PromoteDomainSkillsFrom
    Path to a legacy project repository. Copies missing promote_to_user_level skills, and their
    matching .licenses entries, from <path>\.agents\skills into the user-level skills folder.
.EXAMPLE
    .\adapters\install.ps1 -Target claude-code -DryRun
.EXAMPLE
    .\adapters\install.ps1 -Target claude-code -DryRun -CheckDomainSkills
.EXAMPLE
    .\adapters\install.ps1 -Target claude-code -PromoteDomainSkillsFrom '<path-to-legacy-project>'
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('antigravity', 'claude-code', 'opencode', 'project')]
    [string]$Target,

    [string]$Dest,

    [ValidateSet('link', 'copy')]
    [string]$Mode = 'link',

    [switch]$DryRun,

    [switch]$CheckDomainSkills,

    [string]$PromoteDomainSkillsFrom
)

$ErrorActionPreference = 'Stop'

if ($Target -eq 'project') {
    [Console]::Error.WriteLine('[deprecated] -Target project was removed in v0.2.0 (ADR-0007). Project-level links under .agents\ split from the central repository and are not recreated by a fresh clone. Use a user-level target instead: -Target antigravity, claude-code, or opencode. Then run uv tool install -e . from the repository root to install the dss CLI (ADR-0007, Standard 08).')
    exit 1
}

$HomeDir = $env:USERPROFILE
$AdapterDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $AdapterDir
$CoreAgents = Join-Path $RepoRoot 'AGENTS.md'
$CoreSkills = Join-Path $RepoRoot 'skills'
$CoreStandards = Join-Path $RepoRoot 'standards'
$CoreDecisions = Join-Path $RepoRoot 'decisions'
$CoreTemplates = Join-Path $RepoRoot 'templates'
$AntigravityPlugin = Join-Path (Join-Path $AdapterDir 'antigravity') 'plugin.json'
$DomainManifest = Join-Path $AdapterDir 'domain-skills-manifest.yaml'

switch ($Target) {
    'antigravity' { $DefaultDest = Join-Path $HomeDir '.gemini\config\plugins\drews-science-skills' }
    'claude-code' { $DefaultDest = Join-Path $HomeDir '.claude' }
    'opencode'    { $DefaultDest = Join-Path $HomeDir '.config\opencode' }
}

if (-not $Dest) { $Dest = $DefaultDest }
$Dest = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Dest)

$DomainSkillsDir = Join-Path $Dest 'skills'
if ($Target -eq 'antigravity') { $DomainSkillsDir = Join-Path $HomeDir '.gemini\config\skills' }

$LegacySkillsDir = $null
if ($PromoteDomainSkillsFrom) {
    $LegacyProject = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($PromoteDomainSkillsFrom)
    $LegacySkillsDir = Join-Path $LegacyProject '.agents\skills'
    if (-not (Test-Path -LiteralPath $LegacySkillsDir -PathType Container)) {
        throw 'No legacy skills folder found at the path given to -PromoteDomainSkillsFrom (expected a .agents\skills folder).'
    }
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

function Get-BundlePlan {
    param([string]$BaseDir)
    Get-PlanEntry -Link (Join-Path $BaseDir 'AGENTS.md') -Source $CoreAgents
    Get-PlanEntry -Link (Join-Path $BaseDir 'standards') -Source $CoreStandards
    Get-PlanEntry -Link (Join-Path $BaseDir 'decisions') -Source $CoreDecisions
    Get-PlanEntry -Link (Join-Path $BaseDir 'templates') -Source $CoreTemplates
}

function Test-OwnedCopy {
    param([string]$Link, [string]$Source)
    $Item = Get-Item -LiteralPath $Link -Force
    if (-not $Item.PSIsContainer) { return $true }
    if (-not (Test-Path -LiteralPath $Source -PathType Container)) { return $false }
    $Known = @(Get-ChildItem -LiteralPath $Source -Force | ForEach-Object { $_.Name })
    foreach ($Child in @(Get-ChildItem -LiteralPath $Link -Force)) {
        if ($Known -notcontains $Child.Name) { return $false }
    }
    return $true
}

function Invoke-PlanEntry {
    param([string]$Link, [string]$Source)

    if (-not (Test-Path -LiteralPath $Source)) {
        Write-Host "[skip] source does not exist yet: $Source"
        return
    }

    $SourceFull = [System.IO.Path]::GetFullPath($Source).TrimEnd('\')
    $IsDir = Test-Path -LiteralPath $Source -PathType Container
    $Refresh = $false

    $Existing = Get-Item -LiteralPath $Link -Force -ErrorAction SilentlyContinue
    if ($Existing) {
        if ($Existing.LinkType) {
            $LinkedTo = [string](@($Existing.Target)[0])
            if ($LinkedTo.TrimEnd('\') -ieq $SourceFull) {
                Write-Host "[ok]   already linked: $Link"
            } else {
                Write-Host "[warn] $Link points to a different target ($LinkedTo); left unchanged"
            }
            return
        }
        if (-not (Test-OwnedCopy -Link $Link -Source $Source)) {
            Write-Host "[warn] $Link holds entries that are not in the source; left unchanged (move them aside and re-run to replace it)"
            return
        }
        $Refresh = $true
    }

    if ($DryRun) {
        if ($Refresh) { Write-Host "[dry-run] refresh (replace plain copy): $Link" }
        Write-Host "[dry-run] $Mode : $Link -> $SourceFull"
        return
    }

    if ($Refresh) {
        Remove-Item -LiteralPath $Link -Recurse -Force
        Write-Host "[refresh] removed plain copy: $Link"
    }

    $Parent = Split-Path -Parent $Link
    if (-not (Test-Path -LiteralPath $Parent)) {
        New-Item -ItemType Directory -Path $Parent -Force | Out-Null
    }

    if ($Mode -eq 'copy') {
        Copy-Item -LiteralPath $SourceFull -Destination $Link -Recurse
        Write-Host "[copy] $Link (a copy does not follow later source changes; re-run the installer to refresh it)"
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
    Write-Host "[fallback] copied instead of linked: $Link (live updates disabled; re-run the installer after enabling links to refresh it)"
}

function Read-DomainManifest {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "Domain skills manifest not found: $Path"
    }
    $Lists = @{}
    $Section = $null
    foreach ($Line in Get-Content -LiteralPath $Path) {
        if ($Line -match '^\s*(#.*)?$') { continue }
        if ($Line -match '^([a-z_]+):\s*$') {
            $Section = $Matches[1]
            $Lists[$Section] = @()
            continue
        }
        if ($Line -match '^\S') {
            $Section = $null
            continue
        }
        if ($Section -and $Line -match '^\s+-\s+([A-Za-z0-9._-]+)\s*(#.*)?$') {
            $Lists[$Section] += $Matches[1]
        }
    }
    foreach ($Key in @('replaced_by_dss', 'promote_to_user_level', 'optional_specialty', 'undecided')) {
        if (-not $Lists.ContainsKey($Key)) { throw "Domain skills manifest is missing the '$Key' category: $Path" }
    }
    return $Lists
}

function Copy-DomainLicenses {
    param([string]$Name, [string]$LegacyDir, [string]$SkillsDir)
    $LicSrc = Join-Path $LegacyDir '.licenses'
    if (-not (Test-Path -LiteralPath $LicSrc -PathType Container)) { return }
    $LicDst = Join-Path $SkillsDir '.licenses'
    $Matching = @(Get-ChildItem -LiteralPath $LicSrc -Force | Where-Object { $_.Name -like "*$Name*" })
    foreach ($Lic in $Matching) {
        if ($DryRun) {
            Write-Host "[dry-run] license: $($Lic.Name)"
            continue
        }
        New-Item -ItemType Directory -Path $LicDst -Force | Out-Null
        Copy-Item -LiteralPath $Lic.FullName -Destination (Join-Path $LicDst $Lic.Name) -Recurse -Force
        Write-Host "[promote] license: $($Lic.Name)"
    }
}

function Invoke-DomainSkillCheck {
    param([string]$SkillsDir, [string]$LegacyDir)

    $Lists = Read-DomainManifest -Path $DomainManifest
    $Names = @($Lists['promote_to_user_level'])
    $Present = 0
    $Promoted = 0
    $Missing = 0

    foreach ($Name in $Names) {
        $Dst = Join-Path $SkillsDir $Name
        if (Test-Path -LiteralPath $Dst -PathType Container) {
            $Present++
            Write-Host "[ok]   domain skill at user level: $Name"
            continue
        }
        if (-not $LegacyDir) {
            $Missing++
            Write-Host "[missing] domain skill not at user level: $Name (use -PromoteDomainSkillsFrom to copy it)"
            continue
        }
        $Src = Join-Path $LegacyDir $Name
        if (-not (Test-Path -LiteralPath (Join-Path $Src 'SKILL.md') -PathType Leaf)) {
            $Missing++
            Write-Host "[missing] domain skill not at user level and not in the legacy folder: $Name"
            continue
        }
        if ($DryRun) {
            Write-Host "[dry-run] promote: $Name -> $Dst"
        } else {
            New-Item -ItemType Directory -Path $SkillsDir -Force | Out-Null
            Copy-Item -LiteralPath $Src -Destination $Dst -Recurse
            Write-Host "[promote] copied $Name to user level"
        }
        $Promoted++
        Copy-DomainLicenses -Name $Name -LegacyDir $LegacyDir -SkillsDir $SkillsDir
    }

    $Verb = 'promoted'
    if ($DryRun) { $Verb = 'would be promoted' }
    Write-Host "Domain skills (promote_to_user_level): $Present present, $Promoted $Verb, $Missing missing of $($Names.Count)."
}

$Plan = @()
switch ($Target) {
    'antigravity' {
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'rules\AGENTS.md') -Source $CoreAgents
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'skills') -Source $CoreSkills
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'standards') -Source $CoreStandards
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'decisions') -Source $CoreDecisions
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'templates') -Source $CoreTemplates
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'plugin.json') -Source $AntigravityPlugin
    }
    'claude-code' {
        $Plan += @(Get-SkillPlan -BaseDir (Join-Path $Dest 'skills'))
        $Plan += @(Get-BundlePlan -BaseDir (Join-Path $Dest 'drews-science-skills'))
    }
    'opencode' {
        $Plan += Get-PlanEntry -Link (Join-Path $Dest 'AGENTS.md') -Source $CoreAgents
        $Plan += @(Get-SkillPlan -BaseDir (Join-Path $Dest 'skills'))
        $Plan += @(Get-BundlePlan -BaseDir (Join-Path $Dest 'drews-science-skills'))
    }
}

Write-Host "Target: $Target | Mode: $Mode | Dest: $Dest | DryRun: $DryRun"

foreach ($Entry in $Plan) {
    Invoke-PlanEntry -Link $Entry.Link -Source $Entry.Source
}

if ($CheckDomainSkills -or $LegacySkillsDir) {
    Invoke-DomainSkillCheck -SkillsDir $DomainSkillsDir -LegacyDir $LegacySkillsDir
}

Write-Host 'Done.'
exit 0
