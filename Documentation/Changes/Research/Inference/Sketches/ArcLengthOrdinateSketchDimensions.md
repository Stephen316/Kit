# Arc-length and ordinate sketch dimensions

The standalone SOLIDWORKS catalogue compiles the written `dim-arc-length` and `dim-ordinate` recipes. The arc-length case has a named driving control, fixed-radius support and a distinct 15-to-20-millimetre edit. Reopen checks require the native arc-length type, driving state, arc and endpoint attachments, as well as independently calculated radius, sweep, arc length and midpoint. The ordinate case creates the written three fixed points and a horizontal ordinate group, then checks the 0, 10 and 25 millimetre reference values and their point identities. It has no written parameter edit.

The configured capture C# sources compiled against the installed interop assembly without launching SOLIDWORKS. Offline recipe compilation checked both baselines, the arc-length edit and out-of-domain refusals; an incorrect arc midpoint was rejected. Native annotation creation, attachment roster, solver behavior and independently reopened measurements remain unverified and must pass existing capture gates. No native acceptance is claimed.

The ordinate operation enters a continuing selection mode; see [the ordinate mode gotcha](../../../../Gotchas/Research/Recipes/Authoring/OrdinateSelectionMode.md).
