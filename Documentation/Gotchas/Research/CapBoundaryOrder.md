# Opposite extrusion caps can share all boundary numbers

Checking the seed and the set of four boundary occurrences appears to
identify a face. In the exposed pattern-curve control both caps have
occurrences 1 through 4. Their saved orders are 4,3,2,1 and 4,1,2,3.
Changing only the embedded cap occurrence would select a different
valid cap of that same producer.

Use the [complete face comparison](../../Changes/Research/FaceCapBinding.md)
and retain the repeated chooser aliases. The altered occurrence failed
the ordered comparison during the offline replay. These orders are
observations for one part. Never hardcode them or infer the direction
of a face from the occurrence alone.
