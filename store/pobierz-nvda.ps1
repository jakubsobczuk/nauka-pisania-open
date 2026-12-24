# Oficjalne SDK NV Access, dokładna wersja i zapisane sumy SHA-256.
$ErrorActionPreference = 'Stop'
if (Test-Path nvda-sdk) { throw 'Folder SDK już istnieje.' }
New-Item -ItemType Directory -Path nvda-sdk | Out-Null
$files = @(
    @{ url = 'https://download.nvaccess.org/releases/2026.3.3/nvda_2026.3.3_controllerClient.zip'; path = 'controller.zip'; sha = 'b15fc9eb7b17a27a52f4b5999d6e116ed7a7299aff5370ee275b2cc99191fd4f' },
    @{ url = 'https://raw.githubusercontent.com/nvaccess/nvda/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3/extras/controllerClient/license.txt'; path = 'license.txt'; sha = '36b6d3fa47916943fd5fec313c584784946047ec1337a78b440e5992cb595f89' },
    @{ url = 'https://github.com/nvaccess/nvda/archive/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3.zip'; path = 'NVDA-2026.3.3-upstream-source.zip'; sha = 'f830b1044c8666cd6df3dbd3a48492518e3c3dae0e3e79ea5522d98899d9aa0a' }
)
foreach ($f in $files) {
    $out = Join-Path nvda-sdk $f.path
    Invoke-WebRequest $f.url -OutFile $out
    $hash = (Get-FileHash $out -Algorithm SHA256).Hash
    if ($hash -ne $f.sha) { throw "Niezgodna suma: $($f.path)" }
    Write-Host "$($f.path): SHA-256 OK"
}
