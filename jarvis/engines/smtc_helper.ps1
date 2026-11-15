param (
    [string]$Action = "info"
)

Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { 
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await($op, $t) {
    try {
        $task = $asTaskGeneric.MakeGenericMethod($t).Invoke($null, @($op))
        $task.Wait(1200) | Out-Null
        return $task.Result
    } catch {
        return $null
    }
}

try {
    [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media, ContentType = WindowsRuntime] | Out-Null
    $m = Await ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
    if (-not $m) {
        Write-Output '{"has_session": false, "error": "No SMTC manager"}'
        exit
    }

    $s = $m.GetCurrentSession()
    if (-not $s) {
        $all = $m.GetSessions()
        foreach ($sess in $all) {
            $pb = $sess.GetPlaybackInfo()
            if ($pb -and $pb.PlaybackStatus -eq [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionPlaybackStatus]::Playing) {
                $s = $sess
                break
            }
        }
        if (-not $s -and $all.Count -gt 0) {
            $s = $all[0]
        }
    }

    if (-not $s) {
        Write-Output '{"has_session": false}'
        exit
    }

    $app = $s.SourceAppUserModelId

    if ($Action -eq "pause") {
        $op = $s.TryPauseAsync()
        $res = Await $op ([System.Boolean])
        Start-Sleep -Milliseconds 400
        $status = "$($s.GetPlaybackInfo().PlaybackStatus)"
        Write-Output "{""has_session"": true, ""app"": ""$app"", ""action"": ""pause"", ""success"": $(if ($res) {'true'} else {'false'}), ""status"": ""$status""}"
        exit
    }

    if ($Action -eq "play" -or $Action -eq "resume") {
        $op = $s.TryPlayAsync()
        $res = Await $op ([System.Boolean])
        Start-Sleep -Milliseconds 400
        $status = "$($s.GetPlaybackInfo().PlaybackStatus)"
        Write-Output "{""has_session"": true, ""app"": ""$app"", ""action"": ""play"", ""success"": $(if ($res) {'true'} else {'false'}), ""status"": ""$status""}"
        exit
    }

    # Default: info
    $status = "$($s.GetPlaybackInfo().PlaybackStatus)"
    $title = ""
    $artist = ""
    try {
        $mOp = $s.TryGetMediaPropertiesAsync()
        $media = Await $mOp ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
        if ($media) {
            $title = $media.Title.Replace('"', '\"')
            $artist = $media.Artist.Replace('"', '\"')
        }
    } catch {}

    Write-Output "{""has_session"": true, ""app"": ""$app"", ""status"": ""$status"", ""title"": ""$title"", ""artist"": ""$artist""}"
} catch {
    Write-Output "{""has_session"": false, ""error"": ""$($_.Exception.Message)""}"
}
