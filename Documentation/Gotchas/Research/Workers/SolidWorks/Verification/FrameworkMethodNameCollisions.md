# API method names can collide with framework methods

The capture preflight can find a SOLIDWORKS method with the same name as a C#
framework call. A name match alone does not establish a vendor receiver: the
baseline included `string.Split`, `File.Move` and `Activator.CreateInstance`.
Treat unresolved receiver warnings as suggestions and inspect the call and its
type. Declared `string` receivers are now resolved; unresolved framework calls
can still produce warnings and require review.
