$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root "venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

& $python (Join-Path $root "forge_factory.py") `
  --brief "Answer leave and attendance questions for shore staff; cite sources and refuse unsupported HR topics." `
  --docs (Join-Path $root "demo\hr\documents") `
  --out-dir (Join-Path $root "artifacts\hr_demo_run")

& $python (Join-Path $root "forge_factory.py") `
  --brief "Answer ship-spares stock, price, supplier, and lead-time questions; calculate order totals when asked." `
  --docs (Join-Path $root "demo\spares\documents") `
  --out-dir (Join-Path $root "artifacts\spares_demo_run")
