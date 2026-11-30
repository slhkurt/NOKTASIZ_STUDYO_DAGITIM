from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass(frozen=True)
class DistributionSubmission:
    status: str
    message: str
    external_release_id: str | None = None
    platform_url: str | None = None

class DistributionAdapter(ABC):
    @abstractmethod
    def submit_release(self, release_id: int, platform_code: str) -> DistributionSubmission:
        raise NotImplementedError
