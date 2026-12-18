$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$tb=New-Object System.Windows.Forms.TextBox
try {
    $tb.Text='TRxYZ synthetic selection'
    $tb.Select(0,5)
    $handle=$tb.Handle
    $el=[System.Windows.Automation.AutomationElement]::FromHandle($handle)
    $pattern=$null
    $hasValue=$el.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern,[ref]$pattern)
    if(!$hasValue){throw 'ValuePattern unavailable'}
    if($pattern.Current.Value -ne $tb.Text){throw 'Value mismatch'}
    $textPattern=$null
    $hasText=$el.TryGetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern,[ref]$textPattern)
    $matched=$false
    if($hasText){$matched=@($textPattern.GetSelection() | ForEach-Object {$_.GetText(100)}) -contains 'TRxYZ'}
    [pscustomobject]@{provider='Synthetic WinForms TextBox';valuePattern=$hasValue;textPattern=$hasText;selectionMatches=$matched;noUserWindowRead=$true}|ConvertTo-Json -Compress
} finally {$tb.Dispose()}
