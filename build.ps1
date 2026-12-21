[CmdletBinding()]
param([ValidatePattern('^[0-9A-Fa-f]{64}$')][string]$InstalledReaderHash)
$ErrorActionPreference='Stop'
# Source identity is captured before producing ignored artifacts.
Push-Location $PSScriptRoot
try {
 $commit=(& git rev-parse HEAD).Trim()
 if($LASTEXITCODE -or $commit -notmatch '^[0-9a-f]{40}$'){throw 'Source commit unavailable'}
 $sourceChanges=@(& git status --porcelain=v1 --untracked-files=all)
 if($LASTEXITCODE){throw 'Source status unavailable'}
 $dirty=$sourceChanges.Count -ne 0
 $csc=Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
 $bin=Join-Path $PSScriptRoot 'dist'
 if((Test-Path $bin) -and (Get-ChildItem -LiteralPath $bin -Force | Select-Object -First 1)){throw 'Build requires an empty dist. Preserve the existing package and data.'}
 New-Item $bin -ItemType Directory -Force | Out-Null
 $reader=Join-Path $bin 'SecurityCounts.exe'
 & $csc /nologo /target:exe /codepage:65001 /win32icon:Los.ico "/out:$reader" /reference:System.Web.Extensions.dll Reader.cs
 if($LASTEXITCODE){throw 'Security reader compile error'}
 $readerBuiltHash=(Get-FileHash $reader -Algorithm SHA256).Hash
 $digest=$readerBuiltHash
 if($InstalledReaderHash){
  $old='C:\Program Files\MOON-LOS\SecurityCounts.exe'
  if((Get-FileHash -LiteralPath $old -Algorithm SHA256).Hash -ne $InstalledReaderHash){throw 'Reader mismatch'}
  $digest=$InstalledReaderHash.ToUpperInvariant()
 }
 $pin=Join-Path $bin 'ReaderPin.cs'
 [IO.File]::WriteAllText($pin,('static class ReaderPin { public const string Sha256="'+$digest+'"; }'))
 $output=Join-Path $bin 'MOON-LOS.exe'
 & $csc /nologo /target:winexe /codepage:65001 /win32icon:Los.ico "/out:$output" /reference:System.Web.Extensions.dll /reference:System.Management.dll Los.cs Design.cs Arena.cs Coverage.cs WebObservation.cs Inspector.cs Hunter.cs ReferenceJournal.cs Navigation.cs Cockpit.cs Bound.cs Pins3.cs Join.cs Live.cs Logic.cs Map.cs Studio.cs Alert.cs CaseJournal.cs Care.cs Version15.cs WindowRoute.cs WindowAnalysis.cs WindowInspector.cs WindowHypotheses.cs $pin
 if($LASTEXITCODE){throw 'MOON LOS compile error'}
 $versionInfo=[Diagnostics.FileVersionInfo]::GetVersionInfo($output)
 $major=$versionInfo.FileMajorPart
 if($major -ne 16){throw 'Wrong engine directory for UI'}
 $engineName='engine'+$versionInfo.FileMajorPart+'.'+$versionInfo.FileMinorPart+'.'+$versionInfo.FileBuildPart
 $engine=Join-Path $bin $engineName
 New-Item $engine -ItemType Directory -Force | Out-Null
 Copy-Item -Path reconstruction27.py,reconstruction_report27.py,causal22_candidate.py,causal22_marker.py,causal22_recovery.py,causal22_report.py,causal22_twopass.py,monitor3.py,causal21.py,causal_integrity21.py,causal_plan21.py,causal_adapter21.py,causal_report21.py,causal_source21.py,causal_producer21.py,causal_journal21.py,causal_reader21.py,causal_config21.py,evidence.py,semantics.py,scope3.py,advice3.py,gate3.py,alarm12.py,health10.py,observe5.py,window_analysis.py,layer_evidence.py,hypotheses_v2.py,evidence_graph_fix.py,observation_time_fix.py,window_analysis.schema.json -Destination $engine -Force
 Copy-Item -Path Los.ico,events.ps1,PODRECZNIK.txt -Destination $bin -Force
 $engineHashes=[ordered]@{}
 Get-ChildItem -LiteralPath $engine -File | Sort-Object Name | ForEach-Object {$engineHashes[$_.Name]=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}
 $assets=[ordered]@{}
 foreach($name in @('Los.ico','events.ps1','PODRECZNIK.txt')){$assets[$name]=(Get-FileHash -LiteralPath (Join-Path $bin $name) -Algorithm SHA256).Hash}
 $arena=Join-Path $bin 'arena152'
 New-Item $arena -ItemType Directory -Force | Out-Null
 $arenaHashes=[ordered]@{}
 foreach($file in 'arena_pair.py','arena_host.py','arena_web.py','arena_view.py','arena_watch.py','arena_observer.py','arena_trial.py'){
  Copy-Item $file $arena -Force
  $arenaHashes[$file]=(Get-FileHash (Join-Path $arena $file)).Hash
 }
 $manifest=[ordered]@{schema=2;arena=$arenaHashes;assets=$assets;release=$major;ui_version=[Diagnostics.FileVersionInfo]::GetVersionInfo($output).FileVersion;source_commit=$commit;dirty=$dirty;build_utc=[DateTime]::UtcNow.ToString('o');exe_sha256=(Get-FileHash -LiteralPath $output -Algorithm SHA256).Hash;engine=$engineHashes;reader_sha256=$digest;reader_binary_sha256=$readerBuiltHash;reader_mode=$(if($InstalledReaderHash){'retain-installed'}else{'new-reader'});manual_sha256=(Get-FileHash -LiteralPath (Join-Path $bin 'PODRECZNIK.txt')).Hash}
 $manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $bin 'build-manifest.json') -Encoding UTF8
 Write-Output $output
} finally {Pop-Location}
