$ErrorActionPreference="Stop"
Add-Type -AssemblyName System.Speech
$s=New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice("Microsoft Zira Desktop")
$s.Rate=-1
$fmt=New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,16,1)
$pcm=New-Object byte[] (57*32000)
$lines=@("I need a quote for a filter.","The product is filter fifteen.","I need fifteen units.","Please change the quantity to fifty units.","Yes, that is correct. Please send it for operator review.")
$times=@(4,14,23,33,48)
try {
 for($i=0;$i -lt 5;$i++){
  $m=New-Object System.IO.MemoryStream
  $s.SetOutputToAudioStream($m,$fmt)
  $s.Speak($lines[$i])
  $s.SetOutputToNull()
  $b=$m.ToArray()
  if($b.Length -lt 16000 -or $b.Length -gt 192000){throw "Unexpected duration"}
  $b.CopyTo($pcm,($times[$i]*32000))
  $m.Dispose()
  Write-Output ($b.Length/32000)
 }
 [IO.File]::WriteAllBytes((Join-Path $PSScriptRoot 'runtime/vapi-sentences.pcm'),$pcm)
} finally {$s.Dispose()}
