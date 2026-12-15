[CmdletBinding()]
param([ValidatePattern('^[0-9A-Fa-f]{64}$')][string]$InstalledReaderHash)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 $csc=Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
 $bin=Join-Path $PSScriptRoot 'dist'
 New-Item $bin -ItemType Directory -Force | Out-Null
 $reader=Join-Path $bin 'SecurityCounts.exe'
 & $csc /nologo /target:exe /codepage:65001 /win32icon:Los.ico "/out:$reader" /reference:System.Web.Extensions.dll Reader.cs
 if($LASTEXITCODE){throw 'Security reader compile error'}
 $digest=(Get-FileHash $reader -Algorithm SHA256).Hash
 if($InstalledReaderHash){
  $old='C:\Program Files\MOON-LOS\SecurityCounts.exe'
  if((Get-FileHash -LiteralPath $old -Algorithm SHA256).Hash -ne $InstalledReaderHash){throw 'Reader mismatch'}
  $digest=$InstalledReaderHash.ToUpperInvariant()
 }
 $pin=Join-Path $bin 'ReaderPin.cs'
 [IO.File]::WriteAllText($pin,('static class ReaderPin { public const string Sha256="'+$digest+'"; }'))
 $output=Join-Path $bin 'MOON-LOS.exe'
 & $csc /nologo /target:winexe /codepage:65001 /win32icon:Los.ico "/out:$output" /reference:System.Web.Extensions.dll /reference:System.Management.dll Los.cs Inspector.cs Hunter.cs Navigation.cs Cockpit.cs Bound.cs Pins3.cs Join.cs Live.cs Logic.cs Map.cs Studio.cs Alert.cs Care.cs $pin
 if($LASTEXITCODE){throw 'MOON LOS compile error'}
 $engine=Join-Path $bin 'engine14'
 New-Item $engine -ItemType Directory -Force | Out-Null
 Copy-Item -Path monitor3.py,scope3.py,advice3.py,gate3.py,alarm12.py,health10.py,observe5.py -Destination $engine -Force
 Copy-Item -Path Los.ico,events.ps1,PODRECZNIK.txt -Destination $bin -Force
 Write-Output $output
} finally {Pop-Location}
