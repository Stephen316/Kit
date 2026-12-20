param([string]$InteropAssembly)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/CompileCheck.ps1" -InteropAssembly $InteropAssembly
Add-Type -Path "$PSScriptRoot/SweepInterfaces.cs" -ReferencedAssemblies 'System.Core.dll'
$flags=[Reflection.BindingFlags]'Instance,NonPublic'
$target=[SweepInterfaces]::Capture([SolidWorksCapture])
[SolidWorksCapture].GetField('app',$flags).SetValue($target,[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.ISldWorks]))
[SweepInterfaces]::Owner=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.Sketch])
[SweepInterfaces]::Segment=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.ISketchSegment])
[SweepInterfaces]::Curve=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.ICurve])
[SweepInterfaces]::Data=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.ISweepFeatureData])
[SweepInterfaces]::Selection=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.ISelectionMgr])
$document=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.IModelDoc2])
$owner=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.IFeature])
[SweepInterfaces]::Profile=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.IFeature])
[SweepInterfaces]::PathFeature=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.IFeature])
$method=[SolidWorksCapture].GetMethod('SweepDefinitionReading',$flags)

$alias=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.IFeature])
$edge=[SweepInterfaces]::Make([SolidWorks.Interop.sldworks.IFeature],[SolidWorks.Interop.sldworks.IEdge])
$profile=[SweepInterfaces]::Profile
$pathFeature=[SweepInterfaces]::PathFeature
foreach($name in 'feature','segment','idOnly','markedIdOnly','empty','multiple','missingCurve','wrongOwner','missing','mixed','absentMarks'){
    [SweepInterfaces]::Count=1
    [SweepInterfaces]::MarkedCount=1
    [SweepInterfaces]::DefinitionProfile=$profile
    [SweepInterfaces]::MarkedProfile=$profile
    [SweepInterfaces]::DefinitionPath=$pathFeature
    [SweepInterfaces]::MarkedPath=$pathFeature
    switch($name){
        'segment' { [SweepInterfaces]::DefinitionProfile=[SweepInterfaces]::Segment }
        'idOnly' { [SweepInterfaces]::DefinitionProfile=$alias }
        'markedIdOnly' { [SweepInterfaces]::MarkedProfile=$alias }
        'empty' { [SweepInterfaces]::Count=0 }
        'multiple' { [SweepInterfaces]::Count=2 }
        'missingCurve' { [SweepInterfaces]::DefinitionProfile=$edge; [SweepInterfaces]::Profile=$edge }
        'wrongOwner' { [SweepInterfaces]::MarkedPath=$profile }
        'missing' { [SweepInterfaces]::DefinitionProfile=$null }
        'absentMarks' { [SweepInterfaces]::MarkedCount=0; [SweepInterfaces]::DefinitionProfile=$alias }
        'mixed' { [SweepInterfaces]::DefinitionProfile=@($profile,$pathFeature) }
    }
    $read=$method.Invoke($target,@($document,$owner,[SweepInterfaces]::Profile,$pathFeature,$false,$true,$null))
    [SweepInterfaces]::Profile=$profile
    @{case=$name;reading=$read} | ConvertTo-Json -Compress -Depth 20
}
