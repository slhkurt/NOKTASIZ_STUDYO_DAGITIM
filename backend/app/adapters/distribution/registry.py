from app.adapters.distribution.internal_review import InternalReviewAdapter

def get_distribution_adapter(provider_code: str):
    if provider_code == "internal_review":
        return InternalReviewAdapter()
    raise ValueError(f"No configured distribution adapter for provider: {provider_code}")
