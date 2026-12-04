from __future__ import annotations

from dataclasses import dataclass

from fastapi import Header, HTTPException


@dataclass(frozen=True)
class Principal:
    client: str
    actor: str
    user: str | None


_KEYS = {
    "vastra-web": {"read", "checkout"},
    "vastra-app": {"read", "checkout"},
    "vastra-pos": {"read", "checkout", "stock:write", "price:override", "audit:read"},
    "vastra-warehouse": {"stock:write"},
    "vastra-erp": {"integration:read"},
    "vastra-planner-key": {"planner", "p2:mode"},
    "dev-anita-key": {"planner", "p2:mode"},
}


def require(role: str):
    async def dependency(
        x_api_key: str | None = Header(default=None, alias="X-API-Key"),
        x_user: str | None = Header(default=None, alias="X-User"),
    ) -> Principal:
        roles = _KEYS.get(x_api_key or "")
        if roles is None:
            raise HTTPException(401, "valid X-API-Key required")
        if role not in roles:
            raise HTTPException(403, f"required role: {role}")
        default_user = "Anita" if x_api_key == "dev-anita-key" else None
        user = x_user or default_user
        return Principal(client=x_api_key, actor=user or x_api_key, user=user)

    return dependency