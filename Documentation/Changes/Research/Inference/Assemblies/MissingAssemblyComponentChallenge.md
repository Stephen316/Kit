# Missing assembly component challenge

`MissingComponentChallenge.Challenge` runs an offline paired working-file challenge using one digest-pinned assembly and explicitly supplied, digest-pinned candidate components. It creates private temporary missing and present directories, invokes the existing strict working-file reader in fresh processes, and compares original definition identities, referenced filenames, configurations, candidate hashes and recursive child receipts. It refuses ambiguous names and changed inputs.

This challenge measures the reader's response to candidate availability. A matching filename or linked child does not prove that the candidate is the native component revision; candidate identity, independent native acceptance and portable conversion remain unestablished. It does not modify user files or run a native application.

A fresh-process challenge on the retained `Assembly.SLDASM` (`1b3e01c99ecf948103ddbe1636581f8ad273224352496236263835ef1f929e81`) found definitions 5 and 8 unlinked without candidates. Supplying the two explicit candidate files made the existing working-file recursion link both with holds. A wrong candidate digest was refused. These results establish source-resolution behavior only, not the native revision of either candidate. No native calls or shared-state changes occurred.
