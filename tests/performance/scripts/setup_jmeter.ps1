param([string]$JMeterHome=$env:JMETER_HOME)
$ErrorActionPreference='Stop'
if (!(Get-Command java -ErrorAction SilentlyContinue)) { throw 'Java absent : installez un JDK 17 ou 21 (winget install EclipseAdoptium.Temurin.21.JDK).' }
if (!$JMeterHome) {
  $candidate=Join-Path $HOME 'Downloads\apache-jmeter-5.6.3\apache-jmeter-5.6.3'
  if(Test-Path "$candidate\bin\jmeter.bat"){$JMeterHome=$candidate}
}
if (!$JMeterHome -or !(Test-Path "$JMeterHome\bin\jmeter.bat")) { throw 'Telechargez Apache JMeter depuis https://jmeter.apache.org/download_jmeter.cgi, verifiez SHA512, extrayez le ZIP et renseignez -JMeterHome.' }
$env:JMETER_HOME = (Resolve-Path $JMeterHome).Path
$env:Path="$env:JMETER_HOME\bin;$env:Path"
java -version
Write-Host "JMeter: $env:JMETER_HOME"
Write-Host "JAVA_HOME: $env:JAVA_HOME"
