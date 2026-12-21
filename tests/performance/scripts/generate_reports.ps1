param([Parameter(Mandatory)][string]$Jtl,[Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
. "$PSScriptRoot\setup_jmeter.ps1"
$base=Split-Path $PSScriptRoot -Parent
if(Test-Path $Output){throw 'Choisir un dossier de rapport inexistant.'}
& "$env:JMETER_HOME\bin\jmeter.bat" -g (Resolve-Path $Jtl).Path -o $Output -q "$base\config\jmeter.properties" -j "$Jtl.report.log"
exit $LASTEXITCODE
