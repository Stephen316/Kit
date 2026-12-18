# Unfold and fold selections

Native UnFold and Fold features use a fixed face and selected bend features. The [native API example](https://help.solidworks.com/2024/english/api/sldworksapi/Insert_and_Access_Fold_Feature_Example_CSharp.htm) uses selection mark 1 for the fixed face and mark 4 for bends, with the UnFold feature also selected for Fold. The qualification builder uses those roles and reads both feature definitions after reopening. Native selection and state restoration remain unverified.
