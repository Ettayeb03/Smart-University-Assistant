[CmdletBinding()]
param([int]$Port=8000,[int[]]$LoadUsers=@(2,5,10),[int]$LoadDuration=120,[switch]$AuthorizedTestEnvironment,[switch]$AllowHeavy,[switch]$SkipCold,[switch]$EnforceThresholds)
$ErrorActionPreference='Stop'
if(!$AuthorizedTestEnvironment){throw 'Explicit authorization required to create dedicated test accounts and conversations in the current database.'}
$root=(Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$base=Split-Path $PSScriptRoot -Parent
$python=Join-Path $root '.venv\Scripts\python.exe'
if(!(Test-Path $python)){throw 'Project virtual environment not found.'}
$health=Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 5
if($health.status -ne 'healthy'){throw 'Start the local backend first.'}
& $python -m pip install -r "$base\requirements.txt"
if($LASTEXITCODE -ne 0){throw 'Dependency installation failed.'}
$count=[int](($LoadUsers|Measure-Object -Maximum).Maximum)
if($AllowHeavy){$count=[Math]::Max($count,10)}
if($count -gt 10 -and !$AllowHeavy){throw 'Explicit -AllowHeavy required for profiles above 10.'}
& $python -B "$PSScriptRoot\create_test_users.py" --port $Port --count $count --authorized-test-environment
if($LASTEXITCODE -ne 0){throw 'Test account provisioning failed.'}
$parameters=@{Port=$Port;UsersFile="$base\data\users.csv";LoadUsers=$LoadUsers;LoadDuration=$LoadDuration;AuthorizedTestEnvironment=$true;AllowHeavy=$AllowHeavy;SkipCold=$SkipCold;EnforceThresholds=$EnforceThresholds}
& "$PSScriptRoot\run_all_tests.ps1" @parameters
