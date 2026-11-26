param(
    [string]$ComPort = "COM8",
    [int]$HttpPort = 8080
)

$serial = New-Object System.IO.Ports.SerialPort $ComPort, 9600, "None", 8, "One"
$serial.ReadTimeout = 1000
$serial.Open()

[byte[]]$cmd = 0xFF, 0x01, 0x86, 0x00, 0x00, 0x00, 0x00, 0x00, 0x79
[byte[]]$buf = New-Object byte[] 9

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://localhost:$HttpPort/")
$listener.Start()

Write-Host "CO2 Server running at http://localhost:$HttpPort/ on $ComPort"
Write-Host "Press Ctrl+C to stop."
Start-Process "http://localhost:$HttpPort/"

try {
    while ($listener.IsListening) {
        $context = $listener.GetContext()
        $req = $context.Request
        $res = $context.Response

        if ($req.Url.AbsolutePath -eq "/read") {
            Write-Host "$(Get-Date -Format 'HH:mm:ss') - Reading CO2 value..."
            $serial.DiscardInBuffer()
            $serial.Write($cmd, 0, $cmd.Length)
            Start-Sleep -Milliseconds 120

            $json = '{"error":"timeout"}'
            if ($serial.BytesToRead -ge 9) {
                [void]$serial.Read($buf, 0, 9)
                if ($buf.Get(0) -eq 0xFF -and $buf.Get(1) -eq 0x86) {
                    $co2 = ($buf.Get(2) * 256) + $buf.Get(3)
                    $json = "{`"co2`":$co2}"
                }
            }
            $bytes = [System.Text.Encoding]::UTF8.GetBytes($json)
            $res.ContentType = "application/json"
            $res.OutputStream.Write($bytes, 0, $bytes.Length)
        } else {
            $html = Get-Content -Path "C:\Users\Phili\OneDrive\Developer\CO2-monitor\co2-monitor.html" -Raw -Encoding UTF8
            $bytes = [System.Text.Encoding]::UTF8.GetBytes($html)
            $res.ContentType = "text/html; charset=utf-8"
            $res.OutputStream.Write($bytes, 0, $bytes.Length)
        }
        $res.Close()
    }
} finally {
    $serial.Close()
    $listener.Stop()
}
