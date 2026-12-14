# Native phase disk reserve

Set `KIT_DESKTOP_MIN_SYSTEM_FREE_BYTES` to explicitly require a system-drive reserve before every owned native application launch, including retries and standby admission. It is unset by default. Accepted values range from 512 MiB to 64 GiB. Guarded execution also requires resolved temporary storage on another drive and at least 4 GiB free there. Invalid configuration or an unmet reserve raises before the application starts; it does not weaken native acceptance or create a passed measurement.

For the proposed bounded smoke, use child-only TEMP/TMP on D, a 640 MiB initial C floor, a 512 MiB per-phase floor, one batch, one worker, two depth trials and no standby. A monitor can request draining when the floor is crossed; active owned work is not forcibly killed. A duration limit requests draining rather than a hard process deadline.

Verification is restricted to read-only disk/temporary-path admission checks. No native smoke, monitor or CAD process has been launched. The earlier automatic approval rejection remains in force until a fresh concrete guarded smoke receives approval. A short smoke does not authorize an overnight run or establish a historical disk peak.

Six actual filesystem command checks passed without native execution: unset, valid private D temporary storage, malformed value, below-minimum value, unavailable reserve and same-drive temporary storage. The retained `DiskGuardProof.json` records actual results. The source hook is in the common native `try_launch`, covering native retries and standby as well as ordinary phases. No monitor or smoke process was started.
