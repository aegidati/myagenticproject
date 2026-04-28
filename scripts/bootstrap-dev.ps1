param(
  [string]$BackendDir = "backend",
  [switch]$SkipPythonInstall,
  [switch]$SkipNodeInstall,
  [switch]$IncludeMobile,
  [switch]$RunBackendSmokeTest
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$MinimumPythonVersion = [version]"3.11.0"
$MaximumPythonVersion = [version]"3.12.999"

function Write-Step {
  param([Parameter(Mandatory = $true)][string]$Message)
  Write-Host ""
  Write-Host "==> $Message"
}

function Invoke-CheckedExternalCommand {
  param(
    [Parameter(Mandatory = $true)][string]$Executable,
    [Parameter(Mandatory = $true)][string[]]$CommandArgs,
    [Parameter(Mandatory = $true)][string]$FailureMessage
  )

  & $Executable @CommandArgs
  if ($LASTEXITCODE -ne 0) {
    throw "$FailureMessage (exit code $LASTEXITCODE)."
  }
}

function Test-SupportedPythonVersion {
  param([Parameter(Mandatory = $true)][version]$Version)
  return ($Version -ge $MinimumPythonVersion -and $Version -le $MaximumPythonVersion)
}

function Get-PythonVersionForExecutable {
  param([Parameter(Mandatory = $true)][string]$Executable)

  $output = & $Executable -c "import sys; print('.'.join(map(str, sys.version_info[:3])))" 2>$null
  if ($LASTEXITCODE -ne 0) {
    throw "Unable to detect Python version from $Executable."
  }

  try {
    return [version](($output -join [Environment]::NewLine).Trim())
  }
  catch {
    throw "Invalid Python version output from $Executable."
  }
}

function Get-PythonCandidateInfo {
  param(
    [Parameter(Mandatory = $true)][string]$Command,
    [string[]]$InterpreterArgs = @()
  )

  if ($null -eq (Get-Command $Command -ErrorAction SilentlyContinue)) {
    return $null
  }

  $useNativeErrorPreference = $null -ne (Get-Variable -Name PSNativeCommandUseErrorActionPreference -ErrorAction SilentlyContinue)
  if ($useNativeErrorPreference) {
    $previousNativeErrorPreference = $PSNativeCommandUseErrorActionPreference
    $PSNativeCommandUseErrorActionPreference = $false
  }

  try {
    $probeOutput = & $Command @InterpreterArgs -c "import json, sys; print(json.dumps({'executable': sys.executable, 'version': '.'.join(map(str, sys.version_info[:3]))}))" 2>$null
    $probeExitCode = $LASTEXITCODE
  }
  catch {
    return $null
  }
  finally {
    if ($useNativeErrorPreference) {
      $PSNativeCommandUseErrorActionPreference = $previousNativeErrorPreference
    }
  }

  if ($probeExitCode -ne 0) {
    return $null
  }

  try {
    $probeData = (($probeOutput -join [Environment]::NewLine) | ConvertFrom-Json -ErrorAction Stop)
    $probeVersion = [version]$probeData.version
  }
  catch {
    return $null
  }

  [PSCustomObject]@{
    Command = $Command
    InterpreterArgs = $InterpreterArgs
    Executable = $probeData.executable
    Version = $probeVersion
  }
}

function Get-PreferredPythonInterpreter {
  $candidates = @(
    @{ Command = "py"; InterpreterArgs = @("-3.12") },
    @{ Command = "py"; InterpreterArgs = @("-3.11") },
    @{ Command = "py"; InterpreterArgs = @("-3") },
    @{ Command = "python"; InterpreterArgs = @() },
    @{ Command = "python3"; InterpreterArgs = @() }
  )

  $detected = foreach ($candidate in $candidates) {
    $result = Get-PythonCandidateInfo -Command $candidate.Command -InterpreterArgs $candidate.InterpreterArgs
    if ($null -ne $result) { $result }
  }

  $supported = $detected |
    Where-Object { Test-SupportedPythonVersion -Version $_.Version } |
    Sort-Object Version -Descending |
    Select-Object -First 1

  if ($null -ne $supported) {
    return $supported
  }

  if ($detected.Count -gt 0) {
    $detectedSummary = ($detected |
      Sort-Object Version -Descending |
      ForEach-Object {
        $resolvedArgs = if ($_.InterpreterArgs.Count -gt 0) { " $($_.InterpreterArgs -join ' ')" } else { "" }
        "- $($_.Command)$resolvedArgs -> Python $($_.Version) [$($_.Executable)]"
      }) -join "`n"

    throw "Python version in range $MinimumPythonVersion-$MaximumPythonVersion is required. Unsupported interpreters found:`n$detectedSummary`nInstall Python 3.11 or 3.12 and ensure 'py' or 'python' is available in PATH."
  }

  throw "Python version in range $MinimumPythonVersion-$MaximumPythonVersion is required, but no interpreter was found. Install Python 3.11 or 3.12 and ensure 'py' or 'python' is available in PATH."
}

function New-BackendVenv {
  $venvPython = Join-Path ".venv" "Scripts/python.exe"

  if (Test-Path ".venv") {
    if (-not (Test-Path $venvPython)) {
      throw "Existing virtual environment is incomplete: $venvPython was not found. Delete backend/.venv and rerun bootstrap."
    }

    $venvPythonVersion = Get-PythonVersionForExecutable -Executable $venvPython
    if (-not (Test-SupportedPythonVersion -Version $venvPythonVersion)) {
      throw "Existing virtual environment uses Python $venvPythonVersion, but supported range is $MinimumPythonVersion-$MaximumPythonVersion. Delete backend/.venv and rerun with Python 3.11 or 3.12."
    }

    return $venvPython
  }

  $pythonInfo = Get-PreferredPythonInterpreter
  Write-Host "Using Python $($pythonInfo.Version) from $($pythonInfo.Executable)"

  Invoke-CheckedExternalCommand `
    -Executable $pythonInfo.Command `
    -CommandArgs ($pythonInfo.InterpreterArgs + @("-m", "venv", ".venv")) `
    -FailureMessage "Failed to create virtual environment"

  if (-not (Test-Path $venvPython)) {
    throw "Virtual environment creation finished without producing $venvPython."
  }

  return $venvPython
}

function Install-BackendDependencies {
  param([Parameter(Mandatory = $true)][string]$PythonExe)

  Write-Step "Install backend Python dependencies"

  Invoke-CheckedExternalCommand -Executable $PythonExe -CommandArgs @("-m", "pip", "install", "--upgrade", "pip") -FailureMessage "Failed to upgrade pip"

  if (Test-Path "requirements.txt") {
    Invoke-CheckedExternalCommand -Executable $PythonExe -CommandArgs @("-m", "pip", "install", "-r", "requirements.txt") -FailureMessage "Failed to install requirements.txt dependencies"
  }

  if (Test-Path "pyproject.toml") {
    Invoke-CheckedExternalCommand -Executable $PythonExe -CommandArgs @("-m", "pip", "install", "-e", ".[dev]") -FailureMessage "Failed to install backend package in editable mode"
  }

  Invoke-CheckedExternalCommand -Executable $PythonExe -CommandArgs @("-m", "pip", "check") -FailureMessage "pip dependency check failed"
}

function Test-RequiredPythonImports {
  param(
    [Parameter(Mandatory = $true)][string]$PythonExe,
    [Parameter(Mandatory = $true)][string[]]$RequiredModules
  )

  Write-Step "Validate required Python imports"

  $pythonCode = @"
import importlib
import sys

missing = []
for module_name in sys.argv[1:]:
    try:
        importlib.import_module(module_name)
    except Exception:
        missing.append(module_name)

if missing:
    print(', '.join(missing))
    sys.exit(1)
"@

  $validationOutput = $pythonCode | & $PythonExe - @RequiredModules
  if ($LASTEXITCODE -ne 0) {
    $missingList = (($validationOutput -join [Environment]::NewLine).Trim())
    if ([string]::IsNullOrWhiteSpace($missingList)) {
      throw "Import validation execution failed."
    }

    throw "Missing Python modules after bootstrap: $missingList"
  }
}

function Install-NodeWorkspace {
  Write-Step "Install Node workspace dependencies"

  $pnpm = Get-Command pnpm -ErrorAction SilentlyContinue
  if ($null -eq $pnpm) {
    throw "pnpm not found. Install pnpm and rerun bootstrap, or use -SkipNodeInstall."
  }

  if (-not (Test-Path "pnpm-workspace.yaml")) {
    throw "pnpm-workspace.yaml not found at repository root."
  }

  $filters = @("--filter", "./packages/*", "--filter", "./web")
  if ($IncludeMobile) {
    $filters += @("--filter", "./mobile")
  }

  Invoke-CheckedExternalCommand -Executable "pnpm" -CommandArgs (@("install") + $filters) -FailureMessage "Node workspace install failed"
}

function Invoke-BackendSmokeTest {
  param([Parameter(Mandatory = $true)][string]$PythonExe)

  if (-not (Test-Path "tests/test_health.py")) {
    Write-Host "Smoke test skipped: tests/test_health.py not found."
    return
  }

  Write-Step "Run backend smoke test"
  Invoke-CheckedExternalCommand -Executable $PythonExe -CommandArgs @("-m", "pytest", "-q", "tests/test_health.py") -FailureMessage "Backend smoke test failed"
}

$rootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$rootDir = Split-Path -Parent $rootDir

$summary = [ordered]@{
  Python = "Skipped"
  PythonImports = "Skipped"
  Node = "Skipped"
  SmokeTest = "Skipped"
}

Push-Location $rootDir
try {
  if (-not (Test-Path $BackendDir)) {
    throw "Backend directory not found: $BackendDir"
  }

  if (-not $SkipPythonInstall) {
    Push-Location $BackendDir
    try {
      $python = New-BackendVenv
      Write-Host "Python interpreter ready: $(Resolve-Path $python)"

      Install-BackendDependencies -PythonExe $python
      $summary.Python = "OK"

      $requiredModules = @(
        "fastapi",
        "uvicorn",
        "pydantic",
        "pydantic_settings",
        "pytest",
        "pymongo",
        "jose"
      )
      Test-RequiredPythonImports -PythonExe $python -RequiredModules $requiredModules
      $summary.PythonImports = "OK"

      if ($RunBackendSmokeTest) {
        Invoke-BackendSmokeTest -PythonExe $python
        $summary.SmokeTest = "OK"
      }
    }
    finally {
      Pop-Location
    }
  }

  if (-not $SkipNodeInstall) {
    Install-NodeWorkspace
    $summary.Node = "OK"
  }

  if ($IncludeMobile) {
    Write-Host "Mobile dependencies were included in Node bootstrap."
  }

  Write-Step "Bootstrap summary"
  $summary.GetEnumerator() | ForEach-Object {
    Write-Host ("{0,-14} {1}" -f "$($_.Key):", $_.Value)
  }

  Write-Host ""
  Write-Host "Bootstrap completed successfully."
}
catch {
  Write-Host ""
  Write-Host "BOOTSTRAP FAILED: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
finally {
  Pop-Location
}