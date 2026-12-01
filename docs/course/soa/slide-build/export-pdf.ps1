# Export the deck to PDF with PowerPoint (fonts embedded). Close PowerPoint first.
$pptx = (Resolve-Path (Join-Path $PSScriptRoot "..\SOA-WattPrint-Slide.pptx")).Path
$pdf = [System.IO.Path]::ChangeExtension($pptx, ".pdf")
$app = New-Object -ComObject PowerPoint.Application
try {
  $pres = $app.Presentations.Open($pptx, $true, $false, $false)
  $pres.SaveAs($pdf, 32)   # 32 = ppSaveAsPDF
  $pres.Close()
} finally { $app.Quit() }
Write-Output $pdf
