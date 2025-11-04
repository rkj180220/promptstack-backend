from __future__ import annotations

from typing import Optional, Union
import requests
from fastapi import Header, HTTPException, status
from .config import settings


def get_user_id(user: Union[dict, object]) -> str:
    """Extract user ID from user context (dict or object)"""
    if isinstance(user, dict):
        return user["id"]
    return user.id

# Auth service client
class AuthServiceClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip('/')

    def validate_token(self, token: str) -> dict:
        """Validate token with auth service"""
        try:
            response = requests.post(
                f"{self.base_url}/auth/validate",
                json={"token": token},
                timeout=5
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            return {"valid": False, "user": None, "error": str(e)}

    def get_user_context(self, email: str = None, name: str = None, token: str = None) -> dict:
        """Get user context from auth service (dev headers or token)"""
        try:
            headers = {}
            if email:
                headers["X-User-Email"] = email
            if name:
                headers["X-User-Name"] = name
            if token:
                headers["Authorization"] = f"Bearer {token}"

            response = requests.get(
                f"{self.base_url}/auth/me",
                headers=headers,
                timeout=5
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Auth service unavailable: {str(e)}"
            )


# Initialize auth client
auth_client = AuthServiceClient(settings.auth_service_url)


async def get_current_user(
    authorization: Optional[str] = Header(None),
    x_user_email: Optional[str] = Header(None),
    x_user_name: Optional[str] = Header(None),
):
    """
    Get current user by calling auth service.
    Supports dev headers and JWT tokens.
    """
    # Dev header mode
    if settings.allow_dev_headers and x_user_email:
        user_context = auth_client.get_user_context(email=x_user_email, name=x_user_name)
        return user_context

    # JWT mode
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]
        result = auth_client.validate_token(token)

        if result.get("valid") and result.get("user"):
            return result["user"]
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=result.get("error", "Invalid token")
            )

    # No authentication provided
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unauthorized"
    )

