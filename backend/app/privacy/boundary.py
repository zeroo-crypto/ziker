"""
ZEROo Local Document Agent — Network Boundary Guard & Cloud Consent Manager
"""

import hashlib
import time
from typing import Dict, Optional
from backend.app.core.config import settings
from backend.app.core.exceptions import PrivacyViolationError

class CloudConsentToken:
    def __init__(self, provider: str, payload_preview: str, expiry_seconds: int = 300):
        self.provider = provider
        self.payload_hash = hashlib.sha256(payload_preview.encode("utf-8")).hexdigest()
        self.created_at = time.time()
        self.expires_at = self.created_at + expiry_seconds
        self.used = False

    def is_valid_for(self, provider: str, payload: str) -> bool:
        if self.used:
            return False
        if time.time() > self.expires_at:
            return False
        if self.provider != provider:
            return False
        incoming_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return incoming_hash == self.payload_hash

class PrivacyBoundary:
    """
    Enforces air-gap boundaries and gates all outbound cloud communications.
    """

    def __init__(self):
        self._active_tokens: Dict[str, CloudConsentToken] = {}

    def issue_consent_token(self, provider: str, payload_preview: str) -> str:
        """
        Creates an explicit consent token when human confirms cloud delegation.
        """
        token_obj = CloudConsentToken(provider=provider, payload_preview=payload_preview)
        token_id = f"consent_{token_obj.payload_hash[:16]}"
        self._active_tokens[token_id] = token_obj
        return token_id

    def verify_outbound_request(self, provider: str, payload: str, consent_token_id: Optional[str]) -> bool:
        """
        Validates whether an outbound cloud request is authorized.
        Raises PrivacyViolationError if AIR_GAP_MODE is enabled or consent is missing.
        """
        if settings.AIR_GAP_MODE and not settings.ALLOW_CLOUD_AI:
            raise PrivacyViolationError(
                "Outbound network request blocked: ZEROo is running in strict AIR_GAP_MODE with ALLOW_CLOUD_AI=False."
            )

        if not consent_token_id or consent_token_id not in self._active_tokens:
            raise PrivacyViolationError(
                f"Unauthorized cloud transmission to '{provider}'. Explicit user consent token is required."
            )

        token = self._active_tokens[consent_token_id]
        if not token.is_valid_for(provider, payload):
            raise PrivacyViolationError(
                "Consent token expired, already consumed, or payload does not match approved preview."
            )

        # Mark token as consumed
        token.used = True
        return True

privacy_boundary = PrivacyBoundary()
