# A reservation only describes the earlier reader run

The training review embedded in a frozen projection record was computed
before private comparison. At 2e7e23e38c, the scorer could publish that
record without rerunning the originals. The candidate could change while
reporting the same matched status. A current exclusion checkpoint alone
also cannot establish that the saved training inputs remain intact.

Use the [post-comparison replay](../../Changes/Research/ProjectionOriginals.md).
Keep the original catalogue, manifests, capture reports and saves available
even when the active catalogue changes without adding exposure.
