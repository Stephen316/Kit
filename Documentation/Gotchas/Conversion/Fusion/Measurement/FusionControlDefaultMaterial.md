# Fusion control material follows the application default

The cuboid oracle's independently authored control inherits the current Fusion
body material by default. In the retained baseline run, that material was
Steel at 0.00785 kg/cm³. The generated candidate had the same geometry and
measured Kit Generic Material at 0.001 kg/cm³. The strict gate refused the
receipt because the physical material and mass differed.

Before a new measurement, specify the name and density from the authored model.
The oracle sets them in the independent control and measures the candidate
without modifying it. Use fresh raw stages and retain their original bytes.

See [the material-matched control and measured result](../../../../Changes/Fusion/Adapter/FusionMaterialMatchedOracle.md).
