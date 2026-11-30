import os as OsTools


# live execution must validate the configured spending limit before starting a child process
def ReadBudget() -> int:
    BudgetNano = int(OsTools.environ.get("REVIEW_BUDGET_CENTS", "25")) * 10000000
    if not 10000000 <= BudgetNano <= 100000000000:
        raise ValueError("Invalid live spending budget")
    return BudgetNano
