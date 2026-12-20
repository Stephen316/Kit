# Unrelated capture changes can repeat a rejected request

The capture tools fingerprint covers the whole directory. A different
fingerprint can accompany the same frozen request and the same failing
measurement code. In batches `194b49bd6f6e68fa` and `39ff5ce9a01b7d63`
both helix and composite repeated their respective unchanged-rebuild
exceptions. The ledger retained earlier rejections of both requests.

Compare recipe, role and request digest across active and retired charges.
Use phase timings to investigate the cause separately. Keep the existing
charge until a scoped repair is eligible under the
[retry limit](../../../../Changes/Research/Supervisor/Runtime/RepeatedRequestHold.md).
