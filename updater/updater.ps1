# Keeps Forever Compendium up to date while you play.
#
# An addon cannot reach the internet or change its own files, so this small script does it from
# outside the game. While the game runs it reads the version number on the project's GitHub page,
# once an hour. When that is higher than the installed one, it downloads the new version, checks it,
# puts it in the place of the old one, and shows a small message on top of the game: type /reload.
#
# /reload reads changed code again, but does not find new files or pictures. A version that has those
# would break the addon in the running game, so it goes in when the game is closed; the message says so.
#
# It installs only the two addon folders, and only file types an addon uses: nothing it downloads
# is ever run on the PC. It does not update itself, and it never types or clicks anything in the
# game. Nothing about you or your PC is sent.
#
#   -Mode Now    look once, and install the addon if it is not there yet ("Update Now.cmd")
#   -Mode On     from now on, look whenever the game runs ("Turn On Auto Update.cmd")
#   -Mode Off    stop that ("Turn Off Auto Update.cmd")
#   -Mode Auto   what Windows starts every few minutes: ends at once when the game is not running,
#                and otherwise stays until the game is closed
#   -Mode Message  show -Title and -Text on top of the game, when it runs (for the farm data)
#   -AddOns      the game's AddOns folder, when it cannot be found by itself
param(
    [ValidateSet('Now', 'Auto', 'On', 'Off', 'Message')][string]$Mode = 'Now',
    [string]$AddOns = '',
    [string]$TocUrl = 'https://raw.githubusercontent.com/Shiftingclouds/Wow-Forever-Addon/main/ForeverCompendium/ForeverCompendium.toc',
    [string]$ZipUrl = 'https://codeload.github.com/Shiftingclouds/Wow-Forever-Addon/zip/refs/heads/main',
    [string]$StateDir = (Join-Path $env:LOCALAPPDATA 'ForeverCompendium'),
    [string]$TaskName = 'Forever Compendium Updater',
    [string]$Title = '',
    [string]$Text = '',
    [int]$PollSeconds = 5,
    [int]$CheckSeconds = 3600,
    [int]$MessageSeconds = 60,
    [switch]$NoMessage
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'      # the progress bar makes downloads many times slower
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem

$Main = 'ForeverCompendium'
# The main folder goes last: it carries the version number, so a run that is cut off half way
# still counts as the old version, and the next run does all of it again.
$Folders = @('ForeverCompendium_Data', $Main)
$Allowed = @('.lua', '.toc', '.xml', '.tga', '.blp', '.ttf', '.otf', '.txt', '.md', '.ogg', '.mp3', '.png', '.jpg')
$MaxBytes = 300MB
$Log = Join-Path $StateDir 'update.log'

function Say([string]$text) {
    if ($Mode -ne 'Auto') { Write-Host $text }
    New-Item -ItemType Directory -Force -Path $StateDir | Out-Null
    if ((Test-Path -LiteralPath $Log) -and (Get-Item -LiteralPath $Log).Length -gt 100KB) {
        $kept = Get-Content -LiteralPath $Log -Tail 200
        Set-Content -LiteralPath $Log -Value $kept -Encoding UTF8
    }
    Add-Content -LiteralPath $Log -Value ((Get-Date -Format 'yyyy-MM-dd HH:mm') + '  ' + $text) -Encoding UTF8
}

function Find-AddOns {
    if ($AddOns) { return $AddOns.TrimEnd('\') }
    $games = @()
    foreach ($key in 'HKLM:\SOFTWARE\WOW6432Node\Blizzard Entertainment\World of Warcraft',
                     'HKLM:\SOFTWARE\Blizzard Entertainment\World of Warcraft') {
        $found = Get-ItemProperty -Path $key -ErrorAction SilentlyContinue
        # it names one edition's folder (_retail_): the others are beside it
        if ($found -and $found.InstallPath) { $games += Split-Path -Parent $found.InstallPath.TrimEnd('\') }
    }
    if (${env:ProgramFiles(x86)}) { $games += Join-Path ${env:ProgramFiles(x86)} 'World of Warcraft' }
    foreach ($game in $games) {
        if (Test-Path -LiteralPath (Join-Path $game '_forever_')) {
            return Join-Path $game '_forever_\Interface\AddOns'
        }
    }
    throw 'WoW: Forever was not found on this PC. Run updater.ps1 with -AddOns "<the full path of your AddOns folder>".'
}

function Read-Version([string]$toc) {
    if ($toc -match '(?m)^##\s*Version:\s*(\d+(?:\.\d+){1,3})\s*$') { return [version]$Matches[1] }
    return $null
}

function Get-Installed([string]$target) {
    $toc = Join-Path $target "$Main\$Main.toc"
    if (-not (Test-Path -LiteralPath $toc)) { return $null }
    $version = Read-Version ([IO.File]::ReadAllText($toc))
    if ($null -eq $version) { return [version]'0.0' }
    return $version
}

function Get-Offered {
    $answer = Invoke-WebRequest -UseBasicParsing -Uri $TocUrl -TimeoutSec 30 -UserAgent 'addon-updater'
    $text = $answer.Content
    if ($text -is [byte[]]) { $text = [Text.Encoding]::UTF8.GetString($text) }
    $version = Read-Version $text
    if ($null -eq $version) { throw 'GitHub gave no version number.' }
    return $version
}

# A small message on top of the game. It never takes the keyboard or the mouse away from the game;
# a click on it, or a minute, makes it go.
function Show-Message([string]$title, [string]$text) {
    if ($NoMessage) { return }
    try {
        Add-Type -AssemblyName System.Windows.Forms, System.Drawing
        if (-not ('FcMessage' -as [type])) {
            Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing -TypeDefinition @'
using System;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Windows.Forms;
public class FcMessage : Form {
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    protected override bool ShowWithoutActivation { get { return true; } }
    protected override CreateParams CreateParams {
        get {
            CreateParams p = base.CreateParams;
            p.ExStyle |= 0x08000000 | 0x00000080 | 0x00000008;   // no focus, not in Alt+Tab, on top
            return p;
        }
    }
    protected override void OnPaint(PaintEventArgs e) {
        base.OnPaint(e);
        using (Pen pen = new Pen(Color.FromArgb(150, 120, 255), 2))
            e.Graphics.DrawRectangle(pen, 1, 1, Width - 2, Height - 2);
    }
}
'@
        }
        [void][FcMessage]::SetProcessDPIAware()
        $form = New-Object FcMessage
        $form.FormBorderStyle = 'None'
        $form.StartPosition = 'Manual'
        $form.ShowInTaskbar = $false
        $form.AutoScaleMode = 'None'
        $form.BackColor = [Drawing.Color]::FromArgb(14, 13, 38)
        $top = 16
        foreach ($part in @(@($title, 15, 'Bold', 245), @($text, 12, 'Regular', 205))) {
            $label = New-Object Windows.Forms.Label
            $label.Text = $part[0]
            $label.Font = New-Object Drawing.Font('Segoe UI', $part[1], [Drawing.FontStyle]$part[2])
            $label.ForeColor = [Drawing.Color]::FromArgb($part[3], $part[3], 255)
            $label.AutoSize = $true
            $label.MaximumSize = New-Object Drawing.Size(560, 0)
            $label.Location = New-Object Drawing.Point(22, $top)
            $label.Add_Click({ $form.Close() })
            $form.Controls.Add($label)
            $top += $label.PreferredHeight + 6
        }
        $form.ClientSize = New-Object Drawing.Size(604, ($top + 12))
        $form.Add_Click({ $form.Close() })
        # at the top of the screen the game is on
        $screen = [Windows.Forms.Screen]::PrimaryScreen
        foreach ($process in @(Get-Process -Name 'Wow*' -ErrorAction SilentlyContinue)) {
            if ($process.MainWindowHandle -ne [IntPtr]::Zero) {
                $screen = [Windows.Forms.Screen]::FromHandle($process.MainWindowHandle)
            }
        }
        $area = $screen.Bounds
        $form.Location = New-Object Drawing.Point(($area.X + [int](($area.Width - $form.Width) / 2)), ($area.Y + 90))
        $timer = New-Object Windows.Forms.Timer
        $timer.Interval = $MessageSeconds * 1000
        $timer.Add_Tick({ $form.Close() })
        $timer.Start()
        [Windows.Forms.Application]::Run($form)
        $timer.Dispose()
        $form.Dispose()
    } catch {
        Say ('The message could not be shown: ' + $_.Exception.Message)
    }
}

# Is this game (not another edition of WoW) running? When Windows does not say where a running
# WoW was started from, it counts as this one.
function Test-GameRunning([string]$target) {
    $game = (Split-Path -Parent (Split-Path -Parent $target)).TrimEnd('\') + '\'
    foreach ($process in @(Get-Process -Name 'Wow*' -ErrorAction SilentlyContinue)) {
        if ($process.ProcessName -like 'WowVoice*') { continue }
        $path = $null
        try { $path = $process.Path } catch { $path = $null }
        if (-not $path -or $path.StartsWith($game, [StringComparison]::OrdinalIgnoreCase)) { return $true }
    }
    return $false
}

# Take the two addon folders, and nothing else, out of the download; refuse all of it when
# something in them is not what belongs in an addon.
function Expand-Addon([string]$zip, [string]$into) {
    $root = [IO.Path]::GetFullPath($into).TrimEnd('\') + '\'
    $archive = [IO.Compression.ZipFile]::OpenRead($zip)
    try {
        [long]$bytes = 0
        foreach ($entry in $archive.Entries) {
            $parts = $entry.FullName -split '[\\/]'
            if ($parts.Count -lt 3 -or $Folders -cnotcontains $parts[1] -or -not $entry.Name) { continue }
            $inside = $parts[1..($parts.Count - 1)] -join '\'
            $file = [IO.Path]::GetFullPath((Join-Path $root $inside))
            if (-not $file.StartsWith($root + $parts[1] + '\', [StringComparison]::OrdinalIgnoreCase)) {
                throw "The download has a file outside the addon: $($entry.FullName)"
            }
            if ($Allowed -notcontains [IO.Path]::GetExtension($file)) {
                throw "The download has a kind of file that does not belong in an addon: $inside"
            }
            $bytes += $entry.Length
            if ($bytes -gt $MaxBytes) { throw 'The download is far too large.' }
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $file) | Out-Null
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $file, $false)
        }
    } finally {
        $archive.Dispose()
    }
}

# Every file a folder's list names has to be there.
function Assert-Complete([string]$dir) {
    foreach ($name in $Folders) {
        $toc = Join-Path $dir "$name\$name.toc"
        if (-not (Test-Path -LiteralPath $toc)) { throw "The download is not complete: $name is missing." }
        foreach ($line in [IO.File]::ReadAllLines($toc)) {
            $line = $line.Trim()
            if (-not $line -or $line.StartsWith('#')) { continue }
            if (-not (Test-Path -LiteralPath (Join-Path $dir "$name\$line"))) {
                throw "The download is not complete: $name\$line is missing."
            }
        }
    }
}

function Clear-Folder([string]$path) {
    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force -Confirm:$false }
}

# A run cut off between two renames left a folder under its waiting name: it goes back.
function Repair-Folders([string]$target) {
    foreach ($name in $Folders) {
        $dest = Join-Path $target $name
        if (-not (Test-Path -LiteralPath $dest) -and (Test-Path -LiteralPath "$dest.fc-old")) {
            Rename-Item -LiteralPath "$dest.fc-old" -NewName $name
        }
    }
}

# Copy the new folders beside the old ones, then let them change places; all of it or nothing.
function Install-Addon([string]$from, [string]$target) {
    $done = @()
    try {
        foreach ($name in $Folders) {
            Clear-Folder (Join-Path $target "$name.fc-new")
            Copy-Item -LiteralPath (Join-Path $from $name) -Destination (Join-Path $target "$name.fc-new") -Recurse
        }
        foreach ($name in $Folders) {
            $dest = Join-Path $target $name
            if (Test-Path -LiteralPath $dest) {
                Clear-Folder "$dest.fc-old"
                Rename-Item -LiteralPath $dest -NewName "$name.fc-old"
            }
            $done += $name
            Rename-Item -LiteralPath "$dest.fc-new" -NewName $name
        }
    } catch {
        $why = $_
        foreach ($name in $done) {
            $dest = Join-Path $target $name
            if (Test-Path -LiteralPath "$dest.fc-old") {
                Clear-Folder $dest
                Rename-Item -LiteralPath "$dest.fc-old" -NewName $name
            }
        }
        foreach ($name in $Folders) {
            try { Clear-Folder (Join-Path $target "$name.fc-new") } catch { }
        }
        throw $why
    }
    foreach ($name in $Folders) {
        try { Clear-Folder (Join-Path $target "$name.fc-old") } catch { }
    }
}

# A folder that is a link, or a git checkout, is somebody's working copy.
function Assert-Ours([string]$target) {
    foreach ($name in $Folders) {
        $dest = Join-Path $target $name
        if (-not (Test-Path -LiteralPath $dest)) { continue }
        $linked = (Get-Item -LiteralPath $dest -Force).Attributes -band [IO.FileAttributes]::ReparsePoint
        if ($linked -or (Test-Path -LiteralPath (Join-Path $dest '.git'))) {
            throw "$name in the AddOns folder is a working copy. It was left alone."
        }
    }
}

# What a .toc says apart from its "##" lines: the files, in their order.
function Read-FileList([string]$toc) {
    return (@([IO.File]::ReadAllLines($toc) | ForEach-Object { $_.Trim() } | Where-Object { $_ -and -not $_.StartsWith('#') }) -join '|')
}

# /reload is enough when only code changed. A new file, or another picture or font, is found only
# by a game that is started again.
function Test-NeedsRestart([string]$new, [string]$target) {
    foreach ($name in $Folders) {
        $root = Join-Path $new $name
        foreach ($file in Get-ChildItem -LiteralPath $root -Recurse -File) {
            if (@('.txt', '.md') -contains $file.Extension) { continue }
            $old = Join-Path $target ($name + $file.FullName.Substring($root.Length))
            if (-not (Test-Path -LiteralPath $old)) { return $true }
            if (@('.lua', '.xml') -contains $file.Extension) { continue }
            if ($file.Extension -eq '.toc') {
                if ((Read-FileList $file.FullName) -cne (Read-FileList $old)) { return $true }
            } elseif ((Get-FileHash -LiteralPath $file.FullName).Hash -ne (Get-FileHash -LiteralPath $old).Hash) {
                return $true
            }
        }
    }
    return $false
}

# Download a version higher than $above and check it. Gives back where it is, or nothing when
# there is none. Whoever asked clears its Work folder.
function Get-Update([string]$target, $above) {
    $offered = Get-Offered
    if ($null -ne $above -and $offered -le $above) { return $null }
    Assert-Ours $target
    $work = Join-Path $StateDir ('download-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $work | Out-Null
    try {
        $zip = Join-Path $work 'addon.zip'
        Invoke-WebRequest -UseBasicParsing -Uri $ZipUrl -OutFile $zip -TimeoutSec 600 -UserAgent 'addon-updater'
        $new = Join-Path $work 'new'
        Expand-Addon $zip $new
        Assert-Complete $new
        Remove-Item -LiteralPath $zip -Force
        $version = Get-Installed $new
        if ($null -ne $above -and $version -le $above) { Clear-Folder $work; return $null }
        return [pscustomobject]@{ Version = $version; Dir = $new; Work = $work }
    } catch {
        $why = $_
        try { Clear-Folder $work } catch { }
        throw $why
    }
}

# By hand: look once.
function Update-Once([string]$target) {
    if (-not (Test-Path -LiteralPath $target)) { New-Item -ItemType Directory -Force -Path $target | Out-Null }
    Repair-Folders $target
    $installed = Get-Installed $target
    $update = Get-Update $target $installed
    if (-not $update) { Say "You have the newest version ($installed)."; return }
    try {
        $running = Test-GameRunning $target
        if ($running -and (Test-NeedsRestart $update.Dir $target)) {
            Say "Version $($update.Version) has new files or pictures. Close the game, then run this again."
            return
        }
        Install-Addon $update.Dir $target
        $then = if ($running) { ' Type /reload in the game to use it.' } else { '' }
        if ($null -eq $installed) { Say "Installed version $($update.Version).$then" }
        else { Say "Updated from version $installed to $($update.Version).$then" }
    } finally {
        try { Clear-Folder $update.Work } catch { }
    }
}

# By itself: from the moment the game is seen running until it is closed.
function Watch-Game([string]$target) {
    if (-not (Test-GameRunning $target)) { return }
    # what a run that was cut off (the PC was switched off) left behind
    Get-ChildItem -LiteralPath $StateDir -Directory -Filter 'download-*' -ErrorAction SilentlyContinue |
        Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-1) } |
        ForEach-Object { try { Clear-Folder $_.FullName } catch { } }
    $waiting = $null        # a version that goes in when the game is closed
    $said = ''              # the same trouble is written down once, not every hour
    $next = Get-Date
    try {
        while (Test-GameRunning $target) {
            if ((Get-Date) -ge $next) {
                $next = (Get-Date).AddSeconds($CheckSeconds)
                try {
                    Repair-Folders $target
                    $installed = Get-Installed $target
                    # an addon the player removed is not brought back
                    if ($null -eq $installed) { return }
                    $above = $installed
                    if ($waiting -and $waiting.Version -gt $above) { $above = $waiting.Version }
                    $update = Get-Update $target $above
                    if ($update) {
                        if ($waiting) { Clear-Folder $waiting.Work }
                        $waiting = $update
                        if (Test-NeedsRestart $update.Dir $target) {
                            Say "Version $($update.Version) is ready. It goes in when the game is closed."
                            Show-Message "Forever Compendium $($update.Version) is ready" 'It has new files or pictures, so /reload is not enough. Close the game when it suits you: the update then goes in by itself.'
                        } else {
                            Install-Addon $update.Dir $target
                            Clear-Folder $update.Work
                            $waiting = $null
                            Say "Updated from version $installed to $($update.Version)."
                            Show-Message "Forever Compendium is updated to $($update.Version)" 'Type /reload in the chat to use it.'
                        }
                    }
                    $said = ''
                } catch {
                    if ($said -ne $_.Exception.Message) {
                        $said = $_.Exception.Message
                        Say "Not updated: $said The installed version was left as it was."
                    }
                }
            }
            Start-Sleep -Seconds $PollSeconds
        }
        if ($waiting) {
            $installed = Get-Installed $target
            if ($null -ne $installed -and $waiting.Version -gt $installed) {
                Install-Addon $waiting.Dir $target
                Say "Updated from version $installed to $($waiting.Version)."
            }
        }
    } finally {
        if ($waiting) { try { Clear-Folder $waiting.Work } catch { } }
    }
}

function Enable-AutoUpdate([string]$target) {
    New-Item -ItemType Directory -Force -Path $StateDir | Out-Null
    # its own copy, so that the downloaded folder can be moved or deleted
    $own = Join-Path $StateDir 'updater.ps1'
    if ($PSCommandPath -ne $own) { Copy-Item -LiteralPath $PSCommandPath -Destination $own -Force }
    # conhost --headless: no window, not even a flash, that could take the player out of the game
    $line = '--headless powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "{0}" -Mode Auto -AddOns "{1}" -StateDir "{2}"' -f $own, $target, $StateDir
    $action = New-ScheduledTaskAction -Execute (Join-Path $env:SystemRoot 'System32\conhost.exe') -Argument $line
    # Windows cannot tell a program that a game was started without administrator rights, so it
    # looks every five minutes; the run that finds the game stays until the game is closed
    $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
        -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Force `
        -Description 'While WoW: Forever runs, looks on GitHub once an hour for a newer Forever Compendium and installs it.' | Out-Null
    Say 'Auto update is on. It looks for a new version while the game runs, and tells you when to type /reload.'
}

function Disable-AutoUpdate {
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task) {
        Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    }
    Say 'Auto update is off. The addon stays as it is.'
}

try {
    switch ($Mode) {
        'Off' { Disable-AutoUpdate }
        'Auto' { Watch-Game (Find-AddOns) }
        'Message' { if (Test-GameRunning (Find-AddOns)) { Show-Message $Title $Text } }
        'Now' { Update-Once (Find-AddOns) }
        'On' {
            $target = Find-AddOns
            Enable-AutoUpdate $target
            Update-Once $target
            Say 'This is how a message looks. Click it to close it.'
            Show-Message 'Forever Compendium: auto update is on' 'When a new version is in, a message like this tells you to type /reload. Click it to close it.'
        }
    }
    exit 0
} catch {
    try { Say ('Not updated: ' + $_.Exception.Message + ' The installed version was left as it was.') } catch { }
    exit 1
}
