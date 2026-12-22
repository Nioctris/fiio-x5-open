[CmdletBinding()]
param(
    [ValidateSet('Auto', 'Stock', 'Rockbox', 'RockboxUAC2', 'RockboxUAC2Microframe', 'RockboxUAC2Prebuffer', 'RockboxUAC2ClockDiag', 'RockboxUAC2Sequential', 'RockboxUAC2Async')]
    [string]$Profile = 'RockboxUAC2Async'
)

$profiles = [ordered]@{
    Stock = [pscustomobject]@{
        Pattern = 'VID_2972&PID_0005'
        Services = '^(fiio_usbaudio|fiio_usbaudioks)$'
        Providers = '^(FiiO|Thesycon)'
    }
    Rockbox = [pscustomobject]@{
        Pattern = 'VID_0525&PID_A4A9'
        Services = '^usbaudio2?$'
        Providers = '^Microsoft$'
    }
    RockboxUAC2 = [pscustomobject]@{
        Pattern = 'VID_0525&PID_A4B2'
        Services = '^usbaudio2$'
        Providers = '^Microsoft$'
    }
    RockboxUAC2Microframe = [pscustomobject]@{
        Pattern = 'VID_0525&PID_A4B3'
        Services = '^usbaudio2$'
        Providers = '^Microsoft$'
    }
    RockboxUAC2Prebuffer = [pscustomobject]@{
        Pattern = 'VID_0525&PID_A4B4'
        Services = '^usbaudio2$'
        Providers = '^Microsoft$'
    }
    RockboxUAC2ClockDiag = [pscustomobject]@{
        Pattern = 'VID_0525&PID_A4B5'
        Services = '^usbaudio2$'
        Providers = '^Microsoft$'
    }
    RockboxUAC2Sequential = [pscustomobject]@{
        Pattern = 'VID_0525&PID_A4B6'
        Services = '^usbaudio2$'
        Providers = '^Microsoft$'
    }
    RockboxUAC2Async = [pscustomobject]@{
        Pattern = 'VID_0525&PID_A4C0'
        Services = '^usbaudio2$'
        Providers = '^Microsoft$'
    }
}

$selected = if ($Profile -eq 'Auto') { @($profiles.Keys) } else { @($Profile) }
$signedDrivers = @(Get-CimInstance Win32_PnPSignedDriver)
$results = foreach ($name in $selected) {
    $definition = $profiles[$name]
    $devices = @(Get-PnpDevice -PresentOnly | Where-Object {
        $_.InstanceId -like "*$($definition.Pattern)*"
    })

    foreach ($device in $devices) {
        try {
            $service = (Get-PnpDeviceProperty -InstanceId $device.InstanceId `
                        -KeyName 'DEVPKEY_Device_Service' -ErrorAction Stop).Data
        } catch {
            $service = ''
        }

        $driver = $signedDrivers | Where-Object DeviceID -eq $device.InstanceId |
                  Select-Object -First 1
        [pscustomobject]@{
            Profile = $name
            Status = $device.Status
            Class = $device.Class
            Service = $service
            DriverProvider = $driver.DriverProviderName
            DriverVersion = $driver.DriverVersion
            FriendlyName = $device.FriendlyName
            InstanceId = $device.InstanceId
            IsAudio = ($device.Class -eq 'MEDIA' -or
                       $service -match $definition.Services)
            ExpectedDriver = ($service -match $definition.Services -and
                              $driver.DriverProviderName -match $definition.Providers)
        }
    }
}

if (@($results).Count -eq 0) {
    Write-Error "No present X5 USB audio identity matches profile $Profile."
    exit 2
}

$results | Format-Table Profile, Status, Class, Service, DriverProvider, `
    DriverVersion, FriendlyName -AutoSize

$audio = @($results | Where-Object IsAudio)
if ($audio.Count -eq 0) {
    Write-Error 'The X5 USB identity is present, but it has no audio function.'
    exit 3
}

$failed = @($audio | Where-Object {
    $_.Status -ne 'OK' -or -not $_.ExpectedDriver
})
if ($failed.Count -ne 0) {
    Write-Error 'The X5 audio function is not healthy or uses an unexpected driver.'
    exit 4
}

if (@($results | Where-Object Status -ne 'OK').Count -ne 0) {
    Write-Error 'At least one matching X5 composite child is not healthy.'
    exit 5
}

if ($selected -contains 'RockboxUAC2' -or
    $selected -contains 'RockboxUAC2Microframe' -or
    $selected -contains 'RockboxUAC2Prebuffer' -or
    $selected -contains 'RockboxUAC2ClockDiag' -or
    $selected -contains 'RockboxUAC2Sequential') {
    if (@($results | Where-Object Class -eq 'HIDClass').Count -eq 0) {
        Write-Error 'The UAC2 identity has no healthy HID child.'
        exit 6
    }
    if (@($results | Where-Object Class -eq 'USB').Count -eq 0) {
        Write-Error 'The UAC2 identity has no healthy USB composite parent.'
        exit 7
    }
}

$activeProfiles = ($audio.Profile | Sort-Object -Unique) -join ', '
Write-Host "PASS: healthy X5 USB audio profile: $activeProfiles."
