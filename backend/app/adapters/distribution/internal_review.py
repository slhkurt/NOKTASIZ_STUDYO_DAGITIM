from app.adapters.distribution.base import DistributionAdapter, DistributionSubmission

class InternalReviewAdapter(DistributionAdapter):
    """Queues a release for NOKTASIZ staff review; never calls a music platform."""
    def submit_release(self, release_id: int, platform_code: str) -> DistributionSubmission:
        return DistributionSubmission(
            status="pending_review",
            message="NOKTASIZ iç inceleme kuyruğunda. Bu kayıt müzik platformuna teslim edilmedi.",
        )
