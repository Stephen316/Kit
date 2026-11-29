from typing import Protocol, TypedDict

class RateDecision(TypedDict):
    success: bool

class RateLimiter(Protocol):
    async def limit(self, options: dict[str, str]) -> RateDecision: ...

class ReviewSettings(Protocol):
    REQUEST_RATE: RateLimiter
    REVIEW_REGISTRY: str
    REVIEW_REPOSITORY: str
    REVIEW_REPOSITORY_ID: str
    REVIEW_INSTALLATION_ID: str
    REVIEW_RUNTIME_ENABLED: str
    REVIEW_APP_PRIVATE_KEY: str
    REVIEW_WEBHOOK_SECRET: str

class AccountSettings(TypedDict):
    AppId: int
    MentionCommands: list[str]
    Workflow: str

class ReviewRegistry(TypedDict):
    AccountReview: AccountSettings

class ReviewJobData(TypedDict):
    repository: str
    pull: int
    comment: int
    deadline: float
    head: str
