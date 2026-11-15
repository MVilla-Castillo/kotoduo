# Abre el informe en Word (sin mostrarlo), actualiza el índice y los campos, guarda y exporta PDF opcional.
# Uso: .\docs\actualizar_indice.ps1 [-Pdf ruta.pdf]
# Word se cuelga al abrir archivos de OneDrive mientras se sincronizan: se trabaja sobre una copia temporal.
param([string]$Pdf = "")
$origen = (Join-Path $PSScriptRoot "..\entrega\Informe2_Kotoduo.docx" | Resolve-Path).Path
$copia = Join-Path $env:TEMP "kotoduo_informe_indice.docx"
Copy-Item $origen $copia -Force
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  $doc = $word.Documents.Open($copia)
  foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
  $doc.Fields.Update() | Out-Null
  $doc.Save()
  if ($Pdf) { $doc.ExportAsFixedFormat($Pdf, 17) }  # 17 = wdExportFormatPDF
  "Páginas: $($doc.ComputeStatistics(2))"
  $doc.Close()
} finally {
  $word.Quit()
}
Copy-Item $copia $origen -Force
Remove-Item $copia -Force
