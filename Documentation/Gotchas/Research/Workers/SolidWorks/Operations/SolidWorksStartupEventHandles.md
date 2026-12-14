# Windows event handles require object cleanup

The Windows event query API might be expected to expose a module level `EvtClose` function. The pinned pywin32 installation instead returns handle objects with `Close` methods, and `win32evtlog.EvtClose` is absent. Close each returned event and query handle through its object method. A disposable process and real Application log query exercised this boundary without starting SOLIDWORKS. The absence of matching events does not prove that no crash was logged later.
