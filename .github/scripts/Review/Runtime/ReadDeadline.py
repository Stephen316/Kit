from time import time


# expired queued requests must never consume account execution or publish approval after their promised budget
def ReadDeadline(Context: dict[str, object], Reserve: int = 0) -> float:
    Deadline = Context.get("review_deadline")
    if type(Deadline) not in (int, float):
        raise ValueError("Review request has no verified deadline")
    Remaining = float(str(Deadline)) - time() - Reserve
    if Remaining <= 0:
        raise TimeoutError("Review exceeded its five minute request deadline")
    return Remaining
