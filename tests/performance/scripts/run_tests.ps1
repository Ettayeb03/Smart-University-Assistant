[CmdletBinding()]
param(
 [ValidateSet('smoke','functional','load','stress','endurance','spike','cold_warm')][string]$Scenario,
 [ValidateSet('http','https')][string]$Protocol='http',
 [string]$Server='127.0.0.1',[int]$Port=8000,[int]$Users=0,[int]$Ramp=0,[int]$Duration=0,
 [int]$Iterations=-1,[int]$SpikeExtra=45,[int]$SpikeDelay=60,[int]$SpikeDuration=60,
 [int]$AiTimeoutMs=240000,[int]$SimpleTimeoutMs=30000,[string]$UsersFile='',
 [string]$Dataset='', [double]$MaxErrorPct=-1,[int]$SimpleP95=-1,[int]$AiP95=-1,
 [switch]$EnforceThresholds,[switch]$AllowHeavy,[switch]$AuthorizedTestEnvironment
)
$ErrorActionPreference='Stop'
$base=Split-Path $PSScriptRoot -Parent
$thresholds=Get-Content "$base\config\thresholds.json" -Raw | ConvertFrom-Json
if($MaxErrorPct -eq -1){$MaxErrorPct=$thresholds.max_error_pct}
if($SimpleP95 -eq -1){$SimpleP95=$thresholds.simple_p95_ms}
if($AiP95 -eq -1){$AiP95=$thresholds.ai_p95_ms}
if($MaxErrorPct -le 0 -or $MaxErrorPct -gt 100 -or $SimpleP95 -le 0 -or $AiP95 -le 0){throw 'Invalid thresholds.'}
$root=(Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$python=Join-Path $root '.venv\Scripts\python.exe'
if(!(Test-Path $python)){$python='python'}
. "$PSScriptRoot\setup_jmeter.ps1"
if(!$Scenario){
 $options=@('smoke','functional','load','stress','endurance','spike','cold_warm')
 for($i=0;$i -lt $options.Count;$i++){Write-Host "$($i+1). $($options[$i])"}
 Write-Host '8. Quitter'
 $choice=Read-Host 'Scenario'
 if($choice -eq '8'){exit 0}
 if($choice -notmatch '^[1-7]$'){throw 'Choix invalide'}
 $Scenario=$options[[int]$choice-1]
 if($Scenario -ne 'smoke'){
  $AuthorizedTestEnvironment=(Read-Host 'Base de test autorisee ? (oui/non)') -eq 'oui'
  if(!$UsersFile){$UsersFile=Read-Host 'Chemin vers users.csv (vide si variables environnement et un thread)'}
 }
 if($Scenario -in @('load','stress','endurance','spike')){
  $u=Read-Host 'Nombre utilisateurs (vide = defaut)'
  if($u){$Users=[int]$u}
  $sec=Read-Host 'Duree en secondes (vide = defaut)'
  if($sec){$Duration=[int]$sec}
  if($Scenario -in @('stress','endurance','spike') -or $Users -gt 10){$AllowHeavy=(Read-Host 'Confirmer test lourd ? (oui/non)') -eq 'oui'}
 }
}
if(!$AuthorizedTestEnvironment -and $Server -notin @('localhost','127.0.0.1','::1')){throw 'Cible non locale : autorisation explicite requise.'}
$defaults=@{smoke=@(1,1,60);functional=@(1,1,60);load=@(5,30,300);stress=@(10,60,300);endurance=@(10,60,1800);spike=@(5,10,180);cold_warm=@(1,1,60)}
$d=$defaults[$Scenario]
if($Users -le 0){$Users=$d[0]}
if($Ramp -le 0){$Ramp=$d[1]}
if($Duration -le 0){$Duration=$d[2]}
if($Scenario -in @('smoke','functional','cold_warm') -and $Users -ne 1){throw 'Ce scenario doit utiliser un seul utilisateur.'}
$total=$Users
if($Users -gt 100 -or $Ramp -gt $Duration -or $AiTimeoutMs -le 0 -or $SimpleTimeoutMs -le 0 -or $Iterations -eq 0 -or $Iterations -lt -1){throw 'Invalid load configuration.'}
if($Scenario -eq 'spike'){if($SpikeExtra -le 0 -or $SpikeDelay -lt 1 -or $SpikeDuration -lt 1){throw 'Invalid spike parameters.'};$total+=$SpikeExtra; if($SpikeDelay+$SpikeDuration -ge $Duration){throw 'Conserver une phase de recuperation apres le pic.'}}
if($total -gt 100){throw 'Maximum 100 threads.'}
if(($Scenario -in @('stress','endurance','spike') -or $total -gt 10) -and !$AllowHeavy){throw 'Test lourd : fournir -AllowHeavy apres verification des ressources.'}
if($Scenario -ne 'smoke'){
 if(!$AuthorizedTestEnvironment){throw 'Les tests authentifies modifient la base de test : confirmer avec -AuthorizedTestEnvironment.'}
 if($UsersFile){
  $UsersFile=(Resolve-Path -LiteralPath $UsersFile).Path
  $accounts=@(Import-Csv -LiteralPath $UsersFile)
  if($accounts.Count -lt $total -or @($accounts.email | Select-Object -Unique).Count -lt $total){throw 'Un compte distinct par thread est requis.'}
  if(@($accounts|Where-Object {$_.password -eq 'CHANGE_ME' -or !$_.password -or !$_.email}).Count){throw 'Identifiants non renseignes.'}
 } elseif($total -gt 1 -or !$env:JMETER_TEST_EMAIL -or !$env:JMETER_TEST_PASSWORD){throw 'Fournir les comptes de test via -UsersFile ou les variables JMETER_TEST_EMAIL et JMETER_TEST_PASSWORD (un seul thread).'}
}
$health=Invoke-RestMethod -Uri "${Protocol}://${Server}:${Port}/health" -TimeoutSec 5
if($health.status -ne 'healthy'){throw 'Backend indisponible'}
if(!$Dataset){$Dataset="$base\data\questions_emsi.csv"}
$Dataset=(Resolve-Path -LiteralPath $Dataset).Path
$plan=Get-ChildItem "$base\test_plans" -Filter "*_${Scenario}_test.jmx"
if(!$plan){throw 'Plan inexistant'}
$stamp=(Get-Date -Format 'yyyyMMdd_HHmmss_fff')+"_$Scenario"
$run=New-Item -ItemType Directory -Path "$base\results\$stamp"
$report="$base\reports\$stamp"
$jtl="$($run.FullName)\results.jtl"
[ordered]@{scenario=$Scenario;users=$Users;total_threads=$total;ramp_seconds=$Ramp;duration_seconds=$Duration;iterations=$Iterations;protocol=$Protocol;server=$Server;port=$Port;max_error_pct=$MaxErrorPct;simple_p95_ms=$SimpleP95;ai_p95_ms=$AiP95} | ConvertTo-Json | Set-Content -Encoding utf8 "$($run.FullName)\run_metadata.json" 
$argsList=@('-n','-t',$plan.FullName,'-q',"$base\config\jmeter.properties",'-l',$jtl,'-j',"$($run.FullName)\jmeter.log",'-e','-o',$report,
 "-Jprotocol=$Protocol","-Jhost=$Server","-Jport=$Port","-Jusers=$Users","-Jramp=$Ramp","-Jduration=$Duration","-Jiterations=$Iterations",
 "-Jspike_extra=$SpikeExtra","-Jspike_delay=$SpikeDelay","-Jspike_duration=$SpikeDuration","-Jquestions_file=$Dataset","-Jusers_file=$UsersFile","-Jai_timeout_ms=$AiTimeoutMs","-Jsimple_timeout_ms=$SimpleTimeoutMs")
& "$env:JMETER_HOME\bin\jmeter.bat" @argsList
if($LASTEXITCODE -ne 0 -or !(Test-Path "$report\index.html") -or !(Test-Path $jtl)){throw 'JMeter ou generation du rapport en echec.'}
$analysis=@($jtl,'--output',$run.FullName,'--max-error-pct',$MaxErrorPct,'--simple-p95',$SimpleP95,'--ai-p95',$AiP95)
if($EnforceThresholds -or $Scenario -in @('smoke','functional')){$analysis+='--enforce'}
& $python "$PSScriptRoot\analyze_results.py" @analysis
$code=$LASTEXITCODE
if($code -eq 0){
 $stat=Get-Content "$($run.FullName)\statistics.json" -Raw | ConvertFrom-Json
 $aggregate=@($stat.metrics | Where-Object {$_.scope -eq 'http'})
 if(!$aggregate.Count -or $aggregate[0].total -lt 1){throw 'Empty measurement.'}
 if($Scenario -in @('smoke','functional') -and $aggregate[0].failed -gt 0){$code=2}
 if($Scenario -eq 'functional'){
  $required=@('HTTP POST /auth/login','HTTP POST /chat/conversations','HTTP POST /chat/ask','HTTP GET /chat/conversations/{id}/messages','HTTP DELETE /chat/conversations/{id}')
  $present=@($stat.metrics | Where-Object {$_.scope -eq 'endpoint'} | ForEach-Object endpoint)
  foreach($label in $required){if($label -notin $present){Write-Warning "Missing functional sample: $label";$code=2}}
 }
 Write-Host "JTL: $jtl"
 Write-Host "Dashboard: $report\index.html"
}
exit $code

