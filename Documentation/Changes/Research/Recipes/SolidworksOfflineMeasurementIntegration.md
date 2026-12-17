# Offline SOLIDWORKS measurement integration

The offline measurement extractor incorporates the family definitions and their recorded gaps. Its comparator supports conditional expressions, trigonometric functions, combined and maximum numeric tolerances, explicit case selection and reference values for paired or sequential comparisons. See the [measurement guide](../../../../re/solidworks/RecipeDrafts20261217/Measurements/README.md) for usage and limitations.

The proposals remain unverified. Reference provenance and checkpoint order are not established by the comparator. Many draft observations still need reconciliation, including lifecycle phases without executable checks.

The draft checker reported 325 expected drafts and no errors. Synthetic passing and failing comparator fixtures exercised the new operations and representative existing checks. Two consecutive extractions produced identical definition and gap files. These checks are not native CAD acceptance.
