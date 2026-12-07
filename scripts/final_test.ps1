$env:PYTHONIOENCODING = "utf-8"
function Cap($file, [scriptblock]$sb) {
    $o = (& $sb 2>&1 | Out-String)
    Write-Host $o
    $o | Set-Content "docs\captures\$file" -Encoding utf8
}
Cap "01_tests.txt"    { python -m pytest -q }
Cap "02_demo_all.txt" { python demo_all.py }
Cap "03_detecteur.txt" { python demo_detector.py }
Cap "04_challenge.txt" { python challenge.py }
python -m bench.plots
python -m bench.make_doc
Write-Host "Test final termine : voir docs\DOCUMENTATION.md"
