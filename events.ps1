param([string]$positions)
$ErrorActionPreference='Stop'
$logs=@('System','Application','Microsoft-Windows-Windows Defender/Operational','Security')
if($positions -notmatch '^ids:(-1|[0-9]+)(,(-1|[0-9]+)){3}$'){throw 'invalid cursor'}
$cursor=[long[]]($positions.Substring(4).Split(','))
$all=@()
function Edge($name,$reverse) {
 $q=[System.Diagnostics.Eventing.Reader.EventLogQuery]::new($name,[System.Diagnostics.Eventing.Reader.PathType]::LogName,'*')
 $q.ReverseDirection=$reverse
 $r=[System.Diagnostics.Eventing.Reader.EventLogReader]::new($q)
 try{$ev=$r.ReadEvent();if ($null -eq $ev){return 0};try{return [long]$ev.RecordId}finally{$ev.Dispose()}}finally{$r.Dispose()}
}
for ($i=0;$i -lt 4;$i++) {
 $n=$logs[$i];$c=$cursor[$i];$reset=$false;$lost=$false
 try {
  $last=Edge $n $true
  $first=Edge $n $false
  if ($c -gt $last){$reset=$true;$c=0}
  if ($c -gt 0 -and $c+1 -lt $first){$lost=$true}
  if ($c -lt 0){$filter="*[System[TimeCreated[timediff(@SystemTime) <= 1800000] and EventRecordID <= $last]]"}
  else {$filter="*[System[EventRecordID > $c and EventRecordID <= $last]]"}
  $q=[System.Diagnostics.Eventing.Reader.EventLogQuery]::new($n,[System.Diagnostics.Eventing.Reader.PathType]::LogName,$filter)
  $r=[System.Diagnostics.Eventing.Reader.EventLogReader]::new($q)
  $counts=@{};$seen=0;$to=$c
  try {
   while ($seen -lt 4096) {
    $ev=$r.ReadEvent();if ($null -eq $ev){break}
    try {
     if($c -lt 0 -and $ev.TimeCreated.ToUniversalTime() -lt [datetime]::UtcNow.AddMinutes(-31)){throw 'unexpected historical read'}
     if([long]$ev.RecordId -le $to){throw 'duplicate record'}
     $to=[long]$ev.RecordId;$level=[int]$ev.Level;$id=[int]$ev.Id
     $key="$id/$level";$counts[$key]=1+$counts[$key];$seen++
    }finally{$ev.Dispose()}
   }
  }finally{$r.Dispose()}
  if ($seen -eq 0){if ($c -ge 0 -and $last -gt $c){throw 'read gap'};$to=$last}
  $all+=@{ok=$true;count=$seen;to=$to;gap=($lost -or $reset);more=($to -lt $last);groups=$counts}
 }catch{
  $rootException=$_.Exception.GetBaseException()
  $category=switch ($rootException.GetType().Name){
    'UnauthorizedAccessException' {'denied'}
    'SecurityException' {'denied'}
    'EventLogNotFoundException' {'not_found'}
    'EventLogReadingException' {'read_error'}
    default {'unknown'}
  }
  if($i -eq 3 -and $category -eq 'denied'){
    try{
      $reply=& 'C:\Program Files\MOON-LOS\SecurityCounts.exe' read $cursor[$i]
      if($LASTEXITCODE -eq 0 -and $reply){
        $sample=ConvertFrom-Json -InputObject $reply
        if($sample.ok -eq $true -and $sample.source -eq 'UAC' -and [long]$sample.to -ge 0 -and $sample.count -ge 0 -and $sample.count -le 4096){
          $all+=$sample
          continue
        }
      }
    }catch{}
  }
  $all+=@{category=$category;root=$rootException.GetType().Name;ok=$false;count=0;to=$cursor[$i];gap=$true;more=$false;groups=@{};error=$_.Exception.GetType().Name}}
}
$profiles=@{}
try{
 $fw=New-Object -ComObject HNetCfg.FwPolicy2
 $profiles=@{Domain=[bool]$fw.FirewallEnabled(1);Private=[bool]$fw.FirewallEnabled(2);Public=[bool]$fw.FirewallEnabled(4)}
}catch{}
$all[0]['profiles']=$profiles
$protection=@{}
try{
 $mp=Get-MpComputerStatus -ErrorAction Stop
 if($mp.AMServiceEnabled -is [bool]){$protection['Service']=$mp.AMServiceEnabled}
 if($mp.AntivirusEnabled -is [bool]){$protection['Antivirus']=$mp.AntivirusEnabled}
 if($mp.RealTimeProtectionEnabled -is [bool]){$protection['Realtime']=$mp.RealTimeProtectionEnabled}
 if($mp.DefenderSignaturesOutOfDate -is [bool]){$protection['Signatures']=!$mp.DefenderSignaturesOutOfDate}
}catch{}
try{$protection['EventLog']=((Get-Service EventLog -ErrorAction Stop).Status -eq 'Running')}catch{}
$all[0]['protection']=$protection
ConvertTo-Json -InputObject $all -Depth 5 -Compress
