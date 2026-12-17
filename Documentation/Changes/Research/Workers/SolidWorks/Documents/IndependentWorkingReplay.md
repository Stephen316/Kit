# Independent working save replay

Use the working field learning profile with a part from the pinned validation
snapshot. The learner locates a unique source digest, reopens the checkpoint,
checks the recorded build and ownership, and compares its learned field to
the independent measurement. The receipt labels this validation_replay.
The source is never inserted into training. Unregistered inputs still need
build evidence and remain held.

At fc5f31455e86be9d77e7c1ce9bcbdd95b73642f9 a cold launcher run on archive
0feee8569231bba19e8588c2d561de34af4995afcfb7110c41ac2629240cc021 recovered
0.0101953125 m of X translation. The validation report digest was
101b9ff414c51809676a49b83cd17f8b071f74bdc31800e8dbc1a09e471e8ec5.
Part text properties remained unresolved. This replay adds no new holdouts.
