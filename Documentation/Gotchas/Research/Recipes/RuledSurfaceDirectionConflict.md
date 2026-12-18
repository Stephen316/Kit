# Ruled surface direction conflict

The written `surface-ruled` recipe calls for a surface normal to the block's top face while pointing in ?Y. The top face lies on XY, so its normal is parallel to Z; ?Y lies in that face. A builder cannot assert both directions for the same ruling. The recipe remains unsupported until the intended geometric constraint is resolved.
