param([Parameter(Mandatory)][string]$CasePath, [Parameter(Mandatory)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
$Flags = [Reflection.BindingFlags]'Static,NonPublic'
$Type = [SolidWorksCapture]
$Json = $Type.GetField('Json', $Flags).GetValue($null)
$Number = $Type.GetMethod('NumberValue', $Flags)
$Write = $Type.GetMethod('Write', $Flags)
$Case = $Json.DeserializeObject([IO.File]::ReadAllText($CasePath))
$Values = [Collections.Generic.Dictionary[string,object]]::new()
foreach ($Edit in $Case['options']['program']['edits']) {
    $Row = [Collections.Generic.Dictionary[string,object]]::new()
    $Row.Add('value', $Edit['value'])
    $Value = $Number.Invoke($null, @($Row, 'value'))
    $Values.Add($Edit['parameter'], $Value)
}
$null = $Write.Invoke($null, @($OutputPath, $Values))
