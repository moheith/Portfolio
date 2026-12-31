$ErrorActionPreference = 'Stop'
$bdir = 'c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\blender'
$mdir = 'c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\remotion\public\media'
$rdir = "$bdir\renders"
$py = "$bdir\blender_studio.py"
$bl = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'

function Render-All($mode, $totalFrames, $extraArgName, $extraArgVal) {
  $outDir = if ($mode -eq 'intro') { "$rdir\intro_frames" } else { "$rdir\outro_frames" }
  New-Item -ItemType Directory -Force -Path $outDir | Out-Null
  $chunkSize = 16
  $attempts = 0
  while ($attempts -lt 30) {
    $missing = @()
    for ($i = 0; $i -lt $totalFrames; $i++) {
      $fp = Join-Path $outDir ("f_{0:D4}.png" -f $i)
      if (!(Test-Path $fp) -or (Get-Item $fp).Length -lt 10000) { $missing += $i }
    }
    if ($missing.Count -eq 0) {
      Write-Host "[COMPLETE] $mode $totalFrames/$totalFrames frames ready!"
      return
    }
    $s = $missing[0]
    $e = $s
    for ($k = 1; $k -lt [Math]::Min($chunkSize, $missing.Count); $k++) {
      if ($missing[$k] -eq $e + 1) { $e = $missing[$k] } else { break }
    }
    $attempts++
    Write-Host "[try $attempts] $mode $s..$e ($($missing.Count) left)"
    $oldEA = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & $bl --factory-startup --background --gpu-backend opengl --python $py -- --mode $mode --blend "$bdir\studio.blend" --out $rdir --res 1080x1920 --samples 24 --start_frame $s --end_frame $e $extraArgName $extraArgVal
    $code = $LASTEXITCODE
    $ErrorActionPreference = $oldEA
    if ($code -ne 0) {
      Write-Host "[warn] $mode $s..$e exited $code — retrying next missing frame cleanly"
      Start-Sleep -Seconds 2
    }
  }
  throw "Exceeded max attempts for $mode"
}

Render-All 'intro' 144 '--screen_vid' "$mdir\clip_swarm_hero.mp4"
Render-All 'outro' 180 '--outro_img' "$mdir\poster_card.png"

# Verify contiguous sequences before FFmpeg encode!
$ic = (Get-ChildItem "$rdir\intro_frames" -Filter 'f_*.png').Count
$oc = (Get-ChildItem "$rdir\outro_frames" -Filter 'f_*.png').Count
Write-Host "[verified] INTRO=$ic/144 OUTRO=$oc/180"
if ($ic -ne 144 -or $oc -ne 180) { throw "Incomplete frames: intro=$ic outro=$oc" }

ffmpeg -y -framerate 60 -i "$rdir\intro_frames\f_%04d.png" -c:v libx264 -preset medium -crf 12 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart "$mdir\blender_intro.mp4"
if ($LASTEXITCODE -ne 0) { throw "ffmpeg intro failed" }
ffmpeg -y -framerate 60 -i "$rdir\outro_frames\f_%04d.png" -c:v libx264 -preset medium -crf 12 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart "$mdir\blender_outro.mp4"
if ($LASTEXITCODE -ne 0) { throw "ffmpeg outro failed" }

Write-Host '[SUCCESS] Both Blender 60fps bookends encoded!'
ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames,duration,r_frame_rate -of default=noprint_wrappers=1 "$mdir\blender_intro.mp4"
ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames,duration,r_frame_rate -of default=noprint_wrappers=1 "$mdir\blender_outro.mp4"
