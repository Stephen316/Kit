# Fusion archive re-encoding cannot preserve source extensions

The native-state encoder rereads the reconstructed archive and compares its neutral graph with the original. It used to pass the entire original source record to the projection on readback. The comparison therefore appeared to preserve custom source attributes and version extensions even though the archive contained no records for them.

Construct the readback source record from the supported Fusion format and the original path and digest. Refuse any additional source information before writing. The ordinary SDK and CLI share this check at the encoder boundary. [Fusion source extension guard](../../../../Changes/Fusion/Adapter/Preparation/FusionSourceExtensionGuard.md)
