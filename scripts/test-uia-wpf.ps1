param([string]$Ready)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework
Add-Type -AssemblyName WindowsBase
$w=New-Object Windows.Window
$w.Title='TRxYZ synthetic UIA fixture'
$w.Width=460;$w.Height=130;$w.Left=-15000;$w.Top=-15000
$w.ShowActivated=$false;$w.ShowInTaskbar=$false;$w.WindowStyle='ToolWindow'
$box=New-Object Windows.Controls.TextBox
$box.Text='TRxYZ synthetic selection'
$w.Content=$box
$w.Add_Loaded({
    $box.Select(0,5)
    $h=(New-Object Windows.Interop.WindowInteropHelper($w)).Handle
    [IO.File]::WriteAllText($Ready,([string]$h.ToInt64()))
})
$timer=New-Object Windows.Threading.DispatcherTimer
$timer.Interval=[TimeSpan]::FromSeconds(25)
$timer.Add_Tick({$timer.Stop();$w.Close()})
$timer.Start()
$null=$w.ShowDialog()
