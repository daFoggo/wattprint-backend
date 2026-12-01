# Step 1: update the TOC, list of figures and list of tables in Word, then save the docx.
# Run as its own process: combining this with the export in one script made PowerShell spin at 100% CPU (2026-12-02).
$soa = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\.."))
$docx = Join-Path $soa "BaoCao-SOA-WattPrint.docx"
$word = New-Object -ComObject Word.Application
$word.Visible = $false; $word.DisplayAlerts = 0
$doc = $word.Documents.Open($docx)
# two passes: the first fills the lists, the second corrects page numbers after the lists grew
for ($pass = 1; $pass -le 2; $pass++) { foreach ($t in $doc.TablesOfContents) { $t.Update() } }
$doc.Save()
$doc.Close(0); $word.Quit()
