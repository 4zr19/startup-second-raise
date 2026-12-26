# Makes the PDF copy of the fact sheets with Word. Usage: pwsh scripts/make_pdf.ps1
$folder = Join-Path (Split-Path $PSScriptRoot) 'reports\fact_sheets'
$word = New-Object -ComObject Word.Application
try {
    $word.Visible = $false
    $doc = $word.Documents.Open((Join-Path $folder 'Top10_Fact_Sheets.docx'), $false, $true)
    $doc.ExportAsFixedFormat((Join-Path $folder 'Top10_Fact_Sheets.pdf'), 17)
    "Pages: $($doc.ComputeStatistics(2))"
    $doc.Close($false)
}
finally {
    $word.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word)
}
