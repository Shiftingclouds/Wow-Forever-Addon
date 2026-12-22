using namespace System.Drawing
using namespace System.Drawing.Imaging
using namespace System.Drawing.Drawing2D
# Slice the three transparent source sheets and encode the game textures.
# PowerShell on Windows. -Png also writes lossless source cutouts to build/Artwork.
param([switch]$Png)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$project = Split-Path -Parent $PSScriptRoot
$dest = Join-Path $project 'ForeverCompendium/Art/Painted'
$source = Join-Path $project 'design/paintings'
$pngDir = Join-Path $project 'build/Artwork'
[void](New-Item -ItemType Directory -Path $dest -Force)
if ($Png) { [void](New-Item -ItemType Directory -Path $pngDir -Force) }

function Export-CompendiumTexture([Bitmap]$sheet, [string]$name, [int]$left, [int]$top, [int]$right, [int]$bottom) {
    # Bounds include the antialiased fringe. Retain each painting's proportions.
    $rect = [Rectangle]::FromLTRB($left,$top,$right,$bottom)
    $sprite = $sheet.Clone($rect, [PixelFormat]::Format32bppArgb)
    $width = if ($sheetName -eq 'tomes') {512} elseif ($name -eq 'book') {128} else {64}
    $height = if ($sheetName -eq 'tomes') {256} else {$width}
    $target = [Bitmap]::new($width, $height, [PixelFormat]::Format32bppArgb)
    $g = [Graphics]::FromImage($target)
    try {
        if ($Png) { $sprite.Save((Join-Path $pngDir "$name.png"),[ImageFormat]::Png) }
        $scale = [Math]::Min(($width-4)/$sprite.Width, ($height-4)/$sprite.Height)
        $w = [int][Math]::Round($sprite.Width*$scale)
        $h = [int][Math]::Round($sprite.Height*$scale)
        $g.InterpolationMode = [InterpolationMode]::HighQualityBicubic
        $g.PixelOffsetMode = [PixelOffsetMode]::Half
        $g.DrawImage($sprite, [Rectangle]::new([int](($width-$w)/2),[int](($height-$h)/2),$w,$h))
        $g.Flush()
        # Type 2 uncompressed TGA, 8 alpha bits, bottom-left origin, BGRA rows.
        $bytes = [byte[]]::new(18+4*$width*$height)
        $bytes[2]=2
        [BitConverter]::GetBytes([uint16]$width).CopyTo($bytes,12)
        [BitConverter]::GetBytes([uint16]$height).CopyTo($bytes,14)
        $bytes[16]=32
        $bytes[17]=8
        $data = $target.LockBits([Rectangle]::new(0,0,$width,$height),
            [ImageLockMode]::ReadOnly,[PixelFormat]::Format32bppArgb)
        try {
            for ($row=0; $row -lt $height; $row++) {
                $ptr = [IntPtr]::Add($data.Scan0, $row*$data.Stride)
                [Runtime.InteropServices.Marshal]::Copy($ptr, $bytes, (18+4*$width*($height-1-$row)), 4*$width)
            }
        } finally { $target.UnlockBits($data) }
        [IO.File]::WriteAllBytes((Join-Path $dest "$name.tga"),$bytes)
    } finally { $g.Dispose(); $sprite.Dispose(); $target.Dispose() }
}

# Pixel bounds in the original sheets. Right and bottom are exclusive.
$cuts = @{
    icons = @(
        'book 4 16 316 318', 'home 332 3 603 318', 'crafting 623 57 942 299', 'professions 989 8 1232 315',
        'dungeons 2 318 314 618', 'farms 317 324 620 625', 'favourites 634 323 938 617', 'recent 977 318 1223 625',
        'settings 5 629 314 932', 'item 317 646 626 917', 'recipe 625 642 937 922', 'zone 941 640 1253 917',
        'npc 12 932 313 1250', 'gold 313 955 627 1237', 'pin 664 937 894 1246', 'search 924 938 1238 1246'
    )
    professions = @(
        'tailoring 18 38 348 352', 'enchanting 395 15 694 354', 'blacksmithing 752 23 1065 352', 'alchemy 1107 17 1405 358',
        'herbalism 10 372 348 709', 'mining 377 373 703 707', 'skinning 737 373 1070 705', 'leatherworking 1099 369 1418 708',
        'cooking 8 734 355 1060', 'fishing 377 735 693 1072', 'firstaid 724 741 1070 1068', 'engineering 1083 765 1444 1044'
    )
    tomes = @('valley 4 18 1249 568', 'gate 13 590 1240 1239')
}
foreach ($sheetName in $cuts.Keys) {
    $sheet = [Bitmap]::new((Join-Path $source "$sheetName.png"))
    try {
        foreach ($entry in $cuts[$sheetName]) {
            $parts = $entry.Split(' ')
            Export-CompendiumTexture $sheet @parts
        }
    } finally { $sheet.Dispose() }
}
