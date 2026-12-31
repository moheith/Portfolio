$ErrorActionPreference = 'Stop'
$bdir = 'c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\blender'
$mdir = 'c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\remotion\public\media'
$rdir = "$bdir\renders"
$py = "$bdir\blender_studio.py"
$bl = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'

function Render-Chunk($mode, $start, $end, $extraArgName, $extraArgVal) {
  $outDir = if ($mode -eq 'intro') { "$rdir\intro_frames" } else { "$rdir\outro_frames" }
  New-Item -ItemType Directory -Force -Path $outDir | Out-Null
  # Skip already rendered complete range!
  $missing = @()
  for ($i = $start; $i -le $end; $i++) {
    $fp = Join-Path $outDir ("f_{0:D4}.png" -f $i)
    if (!(Test-Path $fp) -or (Get-Item $fp).Length -lt 10000) { $missing += $i }
  }
  if ($missing.Count -eq 0) {
    Write-Host "[skip] $mode $start..$end already complete"
    return
  }
  $s = $missing[0]; $e = $missing[-1]
  Write-Host "[chunk] $mode $s..$e ($($missing.Count) missing)"
  & $bl --background --python $py -- --mode $mode --blend "$bdir\studio.blend" --out $rdir --res 1080x1920 --samples 20 --start_frame $s --end_frame $e $extraArgName $extraArgVal
  if ($LASTEXITCODE -ne 0) {
    throw "Blender failed on $mode $s..$e with exit $LASTEXITCODE"
  }
}

# Intro: 0..143 (144 frames) in clean VRAM-safe chunks of 36 frames
foreach ($range in @(@(0,35), @(36,71), @(72,107), @(108,143))) {
  Render-Chunk 'intro' $range[0] $range[1] '--screen_vid' "$mdir\clip_swarm_hero.mp4"
}
$ic = (Get-ChildItem "$rdir\intro_frames" -Filter 'f_*.png').Count
Write-Host "[verified] INTRO count = $ic / 144"
if ($ic -ne 144) { throw "INTRO incomplete: $ic/144" }

# Outro: 0..179 (180 frames) in clean VRAM-safe chunks of 45 frames
foreach ($range in @(@(0,44), @(45,89), @(90,134), @(135,179))) {
  Render-Chunk 'outro' $range[0] $range[1] '--outro_img' "$mdir\poster_card.png"
}
$oc = (Get-ChildItem "$rdir\outro_frames" -Filter 'f_*.png').Count
Write-Host "[verified] OUTRO count = $oc / 180"
if ($oc -ne 180) { throw "OUTRO incomplete: $oc/180" }

# Encode lossless-ish intermediate 60fps MP4s!
ffmpeg -y -framerate 60 -i "$rdir\intro_frames\f_%04d.png" -c:v libx264 -preset medium -crf 12 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart "$mdir\blender_intro.mp4"
if ($LASTEXITCODE -ne 0) { throw "ffmpeg intro failed" }
ffmpeg -y -framerate 60 -i "$rdir\outro_frames\f_%04d.png" -c:v libx264 -preset medium -crf 12 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart "$mdir\blender_outro.mp4"
if ($LASTEXITCODE -ne 0) { throw "ffmpeg outro failed" }

Write-Host '[SUCCESS] Both Blender 60fps bookends complete!'
ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames,duration,r_frame_rate -of default=noprint_wrappers=1 "$mdir\blender_intro.mp4"
ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames,duration,r_frame_rate -of default=noprint_wrappers=1 "$mdir\blender_outro.mp4"
