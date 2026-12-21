# A saved decision digest does not validate its inputs

The supervisor used to verify a completed recommendation's bytes on restart while skipping the training comparison. Replacing a training report left the decision digest unchanged. The [restart check](../../Changes/Research/AdviceRestart.md) now replays the original inputs and refuses missing evidence without paying for a replacement decision. Inspect the current supervisor state before using a retained recommendation.
