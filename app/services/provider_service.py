class ProviderService:

    def __init__(self, repository):
        self.repository = repository

    def verify(self, claim):
        result = {
            "provider_id": claim["provider_id"],
            "provider_verified": False,
            "network_type": None,
            "reason": None
        }

        if not claim["provider_id"]:
            result["reason"] = "PROVIDER_ID_MISSING"
            return result

        provider = self.repository.get_provider(
            claim["provider_id"]
        )

        if not provider:
            result["reason"] = "PROVIDER_NOT_FOUND"
            return result

        result["provider_name"] = provider["provider_name"]
        result["provider_type"] = provider["provider_type"]

        networks = self.repository.get_provider_network(
            provider_id=claim["provider_id"],
            plan_id=claim["plan_id"],
            start_date=claim["service_start_date"],
            end_date=claim["service_end_date"]
        )

        if not networks:
            result["reason"] = "NETWORK_INFORMATION_NOT_FOUND"
            return result

        if len(networks) > 1:
            result["reason"] = "AMBIGUOUS_NETWORK_INFORMATION"
            return result

        verified_network = networks[0]["network_type"]

        result["network_type"] = verified_network
        result["reported_network_type"] = claim["network_type"]

        if claim["network_type"] not in {
            "UNKNOWN", None, verified_network
        }:
            result["reason"] = "NETWORK_INFORMATION_MISMATCH"
            return result

        result["provider_verified"] = True
        result["reason"] = "PROVIDER_VERIFIED"

        return result