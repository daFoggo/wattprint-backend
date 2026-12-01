# Step 2: export the saved docx to PDF with Word (two-argument call; PDF format 17).
# Kept deliberately close to the variant that worked: other shapes (Join-Path'd paths, ComputeStatistics
# after export) hung Word or spun PowerShell at 100% CPU on 2026-12-02.
$soa = Split-Path (Split-Path $PSScriptRoot)
$word = New-Object -ComObject Word.Application
$word.Visible=$false; $word.DisplayAlerts=0
$doc=$word.Documents.Open("$soa\BaoCao-SOA-WattPrint.docx")
"opened"
$doc.ExportAsFixedFormat("$soa\BaoCao-SOA-WattPrint.pdf", 17)
"exported"
$doc.Close(0); $word.Quit()
