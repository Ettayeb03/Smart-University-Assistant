param([int]$Port=8000,[string]$UsersFile='',[int[]]$LoadUsers=@(2,5,10),[int]$LoadDuration=120,
 [switch]$AuthorizedTestEnvironment,[switch]$AllowHeavy,[switch]$EnforceThresholds,[switch]$SkipCold)
$ErrorActionPreference='Stop'
if(!$AuthorizedTestEnvironment){throw 'Authorization to create dedicated test data on target backend required.'}
if(!$UsersFile){$UsersFile=Join-Path (Split-Path $PSScriptRoot -Parent) 'data\users.csv'}
$UsersFile=(Resolve-Path -LiteralPath $UsersFile).Path
if($LoadDuration -lt 30 -or !$LoadUsers.Count -or @($LoadUsers | Where-Object {$_ -lt 1 -or $_ -gt 100}).Count){throw 'Invalid load settings.'}
$accounts=@(Import-Csv -LiteralPath $UsersFile)
$max=($LoadUsers|Measure-Object -Maximum).Maximum
if($AllowHeavy){$max=[Math]::Max(10,$max)}
if($accounts.Count -lt $max){throw "Need at least $max dedicated test accounts."}
if($max -gt 10 -and !$AllowHeavy){throw 'High load requires -AllowHeavy.'}
$pwsh=(Get-Process -Id $PID).Path
$runner=Join-Path $PSScriptRoot 'run_tests.ps1'
$baseArgs=@('-NoProfile','-File',$runner,'-Port',"$Port",'-AuthorizedTestEnvironment','-UsersFile',$UsersFile)
if($EnforceThresholds){$baseArgs+='-EnforceThresholds'}
if($AllowHeavy){$baseArgs+='-AllowHeavy'}
function Invoke-Scenario([string]$Name,[string[]]$Extra=@()){
 Write-Host "Starting $Name $Extra"
 # Separate process: run_tests.ps1 has its own exit code.
 & $pwsh @baseArgs '-Scenario' $Name @Extra
 if($LASTEXITCODE -ne 0){throw "Scenario $Name failed (exit $LASTEXITCODE). Further load skipped."}
}
try{
 Invoke-Scenario 'smoke'
 if(!$SkipCold){Invoke-Scenario 'cold_warm'}
 Invoke-Scenario 'functional'
 foreach($n in ($LoadUsers|Sort-Object -Unique)){Invoke-Scenario 'load' @('-Users',"$n",'-Ramp','10','-Duration',"$LoadDuration")}
 if($AllowHeavy){
   Invoke-Scenario 'stress' @('-Users','10','-Ramp','30','-Duration','300')
   Invoke-Scenario 'spike' @('-Users','2','-SpikeExtra','3','-SpikeDelay','60','-SpikeDuration','60','-Duration','180')
   Invoke-Scenario 'endurance' @('-Users','10','-Ramp','60','-Duration','1800')
 }
}finally{
 $root=(Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
 $python=Join-Path $root '.venv\Scripts\python.exe'
 if(!(Test-Path $python)){$python='python'}
 & $python "$PSScriptRoot\generate_summary.py"
 if($LASTEXITCODE -ne 0){Write-Warning 'Summary generation failed; review results.'}
}

