# Wowhead opener for Forever Compendium.
#
# The game cannot open a web browser. This small helper closes that gap: while it runs,
# it watches the clipboard, and when a Wowhead address for WoW: Forever is copied (as the
# Compendium does when you right-click a name), it opens that page in your default browser.
#
# It only ever acts on text that is exactly one Wowhead "forever" address. Anything else on
# the clipboard is ignored and never sent anywhere. Close its window to stop it.
#
# Start it with "Start Wowhead Opener.cmd" in this folder.

$pattern = '^https://www\.wowhead\.com/forever/[A-Za-z0-9=?&%+._~/-]+$'
$last = ''

Write-Host 'Wowhead opener is running.'
Write-Host 'Right-click a name in Forever Compendium (with /fc copy on, or press Ctrl+C in the address box)'
Write-Host 'and the page opens in your browser. Close this window to stop.'
Write-Host ''

# Whatever is on the clipboard when this starts is not opened.
try { $last = [string](Get-Clipboard -Raw -ErrorAction Stop) } catch { $last = '' }

while ($true) {
    Start-Sleep -Milliseconds 300
    try {
        $text = [string](Get-Clipboard -Raw -ErrorAction Stop)
    } catch {
        continue
    }
    if ($null -eq $text) { continue }
    $text = $text.Trim()
    if ($text -eq $last) { continue }
    $last = $text
    if ($text.Length -le 300 -and $text -match $pattern) {
        Write-Host ("Opening " + $text)
        Start-Process $text
    }
}
