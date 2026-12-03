from typing import Literal

# an explicit construction mode keeps historical shared prepared archives reproducible
KSpanFinishMode = Literal["shared", "direct-modern-v1"]
