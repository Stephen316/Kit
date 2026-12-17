# SPDX-License-Identifier: MIT
param([Parameter(Mandatory=$true)][string]$InputPath)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Web.Extensions
$Json = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$Values = $Json.DeserializeObject([IO.File]::ReadAllText($InputPath))
$Numbers = New-Object 'System.Collections.Generic.List[double]'
foreach ($Value in $Values) {
    $Numbers.Add([Convert]::ToDouble($Value))
}
$Json.Serialize($Numbers)
