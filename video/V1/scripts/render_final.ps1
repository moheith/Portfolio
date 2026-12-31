$ErrorActionPreference = 'Stop'
$r = 'c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\remotion'
$out = 'c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\out'
$work = 'C:\Users\adith\.gemini\antigravity\brain\c3e26a18-d5aa-44fc-891c-6b6f738392a1\scratch\reel\final_build'
New-Item -ItemType Directory -Force -Path $out,$work | Out-Null

'{"showSafeZone":false,"audioMode":"full","hasBlenderBookends":true}' | Set-Content "$work\props_full.json" -Encoding UTF8
'{"showSafeZone":false,"audioMode":"sfx","hasBlenderBookends":true}' | Set-Content "$work\props_sfx.json" -Encoding UTF8
'{"showSafeZone":false,"audioMode":"mute","hasBlenderBookends":true}' | Set-Content "$work\props_cover.json" -Encoding UTF8

Set-Location $r
Write-Host '[1/5] Typechecking...'
npx tsc --noEmit
if ($LASTEXITCODE -ne 0) { throw "tsc failed" }

Write-Host '[2/5] Bundling Remotion app...'
Remove-Item -Recurse -Force "$work\bundle" -ErrorAction SilentlyContinue
npx remotion bundle src/index.ts --out-dir "$work\bundle" --log=error
if ($LASTEXITCODE -ne 0) { throw "bundle failed" }

Write-Host '[3/5] Rendering COVER (frame 330 — hero drop peak crisp)...'
npx remotion still "$work\bundle" MohiethReel "$out\mohieth-reel-cover-1080x1920.png" --frame=330 --props="$work\props_cover.json" --gl=swiftshader --log=error
if ($LASTEXITCODE -ne 0) { throw "cover render failed" }

Write-Host '[4/5] Rendering FULL MASTER (1920 frames @ 1080x1920 60fps + Sparta audio)...'
$rawFull = "$work\raw_full.mp4"
npx remotion render "$work\bundle" MohiethReel $rawFull --props="$work\props_full.json" --codec=h264 --crf=16 --pixel-format=yuv420p --color-space=bt709 --concurrency=4 --gl=swiftshader --log=error
if ($LASTEXITCODE -ne 0) { throw "full render failed" }

# Re-mux with strict Instagram delivery flags (+faststart, AAC 320k 48kHz, bt709 tags)
Write-Host '[5/5] Final FFmpeg packaging (FULL + SFX-ONLY)...'
$fullOut = "$out\mohieth-reel-full-1080x1920-60fps.mp4"
$sfxOut = "$out\mohieth-reel-sfx-only-1080x1920-60fps.mp4"
$sfxWav = 'c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\remotion\public\audio\master_sfx_32s.wav'

ffmpeg -y -i $rawFull -c:v copy -c:a aac -b:a 320k -ar 48000 -ac 2 -movflags +faststart $fullOut
if ($LASTEXITCODE -ne 0) { throw "ffmpeg full mux failed" }

# Fast stream copy video + swap to SFX-ONLY 48kHz AAC track (zero re-encode quality loss!)
ffmpeg -y -i $rawFull -i $sfxWav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 320k -ar 48000 -ac 2 -shortest -movflags +faststart $sfxOut
if ($LASTEXITCODE -ne 0) { throw "ffmpeg sfx mux failed" }

Write-Host '[QA] Running verify_reel.py...'
python 'c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\scripts\verify_reel.py'
Get-Item $fullOut,$sfxOut,"$out\mohieth-reel-cover-1080x1920.png" | Select-Object Name, Length
