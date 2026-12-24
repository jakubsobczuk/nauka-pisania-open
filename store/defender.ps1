param([Parameter(Mandatory=$true)][string]$Folder,
      [Parameter(Mandatory=$true)][string]$Report,
      [string[]]$Names = @("NaukaPisania.exe","NaukaPisania-Setup-x64.exe"))
$ErrorActionPreference = 'Stop'
$result = [ordered]@{ checked = $false; status = 'unavailable'; message = ''; files = @() }
try {
    $mp = Get-MpComputerStatus -ErrorAction Stop
    $result['engine'] = $mp.AMEngineVersion
    $result['signatures'] = $mp.AntivirusSignatureVersion
    $result['antivirusEnabled'] = $mp.AntivirusEnabled
    $result['serviceEnabled'] = $mp.AMServiceEnabled
    $result['realTimeProtectionEnabled'] = $mp.RealTimeProtectionEnabled
    if (!$mp.AntivirusEnabled -or !$mp.AMServiceEnabled) {
        $result.message = 'Defender Antivirus is not enabled on this GitHub-hosted runner.'
    } else {
        $candidates = @(
            (Join-Path $env:ProgramFiles 'Windows Defender\MpCmdRun.exe')
        )
        $platform = Join-Path $env:ProgramData 'Microsoft\Windows Defender\Platform'
        if (Test-Path $platform) {
            $candidates = @(Get-ChildItem "$platform\*\MpCmdRun.exe" |
                Sort-Object LastWriteTime -Descending | ForEach-Object FullName) + $candidates
        }
        $cmd = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
        if (!$cmd) { throw 'MpCmdRun.exe unavailable.' }
        $result.checked = $true
        $result.status = 'scan_completed_no_detection_reported'
        foreach ($name in $Names) {
            $path = (Resolve-Path (Join-Path $Folder $name)).Path
            $before = (Get-FileHash $path -Algorithm SHA256).Hash
            # Custom scan without remediation: ignores exclusions, reports detections.
            # This does not change persistent settings or real-time protection.
            $lines = @(& $cmd -Scan -ScanType 3 -File $path -DisableRemediation 2>&1 | ForEach-Object { "$_" })
            $code = $LASTEXITCODE
            $unchanged = (Test-Path $path) -and ((Get-FileHash $path -Algorithm SHA256).Hash -eq $before)
            $result.files += [ordered]@{ name = $name; sha256 = $before; exitCode = $code; unchanged = $unchanged; output = $lines }
            if ($code -ne 0 -or !$unchanged -or ($lines -match 'skipped|not scanned|Scan failed|Threat Name|Threat detected|Threat found|Malware detected|Error:')) { $result.status = 'attention_required' }
        }
        $result.message = 'Custom scan ignores exclusions and does not take remediation actions. Review the engine output; zero exit is not a Microsoft cloud review or signing.'
    }
} catch {
    $result.status = 'unavailable_or_error'
    $result.message = $_.Exception.Message
}
$result | ConvertTo-Json -Depth 6 | Set-Content $Report -Encoding UTF8
Get-Content $Report
if ($result.status -eq 'attention_required') { throw 'Defender scan needs attention.' }
