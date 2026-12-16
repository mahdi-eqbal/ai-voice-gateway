param([string]$File, [switch]$Benchmark)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$catalog=Get-Content fixtures/catalog.json -Raw|ConvertFrom-Json
$numbers=@{1='one';2='two';15='fifteen';50='fifty'}
$phrases=@('human','quote filter','quote valve')
foreach($product in $catalog.psobject.Properties.Value){
 foreach($number in $numbers.Values){$phrases+="quote $product $number each"}
}
$r=[System.Speech.Recognition.SpeechRecognitionEngine]::new()
$choices=[System.Speech.Recognition.Choices]::new([string[]]$phrases)
$builder=[System.Speech.Recognition.GrammarBuilder]::new($choices)
$builder.Culture=[cultureinfo]'en-US'
$r.LoadGrammar([System.Speech.Recognition.Grammar]::new($builder))
function Read-Clip($path){
 $timer=[diagnostics.stopwatch]::StartNew()
 $r.SetInputToWaveFile($path)
 $result=$r.Recognize([timespan]::FromSeconds(12))
 $r.SetInputToNull()
 [ordered]@{text=$result.Text;confidence=$result.Confidence;ms=$timer.ElapsedMilliseconds;peak=(Get-Process -Id $PID).PeakWorkingSet64}
}
if(!$Benchmark){Read-Clip $File|ConvertTo-Json -Compress; exit}
$s=[System.Speech.Synthesis.SpeechSynthesizer]::new()
$s.SelectVoice('Microsoft David Desktop')
$fmt=[System.Speech.AudioFormat.SpeechAudioFormatInfo]::new(16000,16,1)
$i=0
foreach($case in (Get-Content fixtures/baseline.json -Raw|ConvertFrom-Json).audio){
 $path=Join-Path $PWD "runtime/clip$($i++).wav"
 $phrase="quote $($catalog.($case[0])) $($numbers[[int]$case[1]]) each"
 $s.SetOutputToWaveFile($path,$fmt)
 $s.Speak($phrase)
 $s.SetOutputToNull()
 $row=Read-Clip $path
 $row.expected=$phrase
 $row.hash=(Get-FileHash $path).Hash
 $row|ConvertTo-Json -Compress
}
