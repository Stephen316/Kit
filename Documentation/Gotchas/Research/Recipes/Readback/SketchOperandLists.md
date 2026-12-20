# Sketch relation APIs expose separate operand lists

A current sketch proxy need not identify the entity used to define a relation.
A point ID can also recur in another sketch. Record the results of
`GetEntities` and `GetDefinitionEntities2` independently. Preserve order and
missing observations in each list. Never zip the lists or infer a shared
archive identity from the same numeric ID.
