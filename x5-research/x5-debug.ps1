param(
    [string]$Port = "<COM_PORT>",
    [ValidateSet("ping", "lcd", "fast-on", "fast-off", "hwstub", "help")]
    [string]$Command = "lcd",
    [int]$TimeoutMs = 3000
)

$serial = [System.IO.Ports.SerialPort]::new(
    $Port,
    115200,
    [System.IO.Ports.Parity]::None,
    8,
    [System.IO.Ports.StopBits]::One
)
$serial.NewLine = "`n"
$serial.ReadTimeout = 200
$serial.WriteTimeout = $TimeoutMs

try {
    $serial.Open()
    $serial.DiscardInBuffer()
    $serial.Write("$Command`n")

    $deadline = [DateTime]::UtcNow.AddMilliseconds($TimeoutMs)
    $reply = ""
    while ([DateTime]::UtcNow -lt $deadline) {
        try {
            $reply += $serial.ReadExisting()
            if ($reply.Contains("`n")) {
                break
            }
        }
        catch [System.TimeoutException] {
        }
        Start-Sleep -Milliseconds 25
    }

    if (-not $reply) {
        throw "No response from $Port within $TimeoutMs ms"
    }
    $reply.Trim()
}
finally {
    if ($serial.IsOpen) {
        $serial.Close()
    }
    $serial.Dispose()
}
