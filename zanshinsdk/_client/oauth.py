from __future__ import annotations

from typing import Dict, Optional, Union
from uuid import UUID

import httpx

from zanshinsdk.common.validators import validate_class, validate_uuid

_PROVIDERS = frozenset(
    (
        "gworkspace",
        "slack",
        "bitbucket",
        "jira",
        "gitlab",
        "salesforce",
        "zendesk",
        "zoom",
    )
)
_LEGACY_PROVIDERS = _PROVIDERS - {"zoom"}


class _OAuthEndpoints:
    @staticmethod
    def _oauth_path(provider: str, suffix: str, legacy: bool) -> str:
        validate_class(provider, str)
        if provider not in (_LEGACY_PROVIDERS if legacy else _PROVIDERS):
            raise ValueError("Unsupported OAuth provider")
        if legacy and provider != "zendesk":
            return f"/{provider}/oauth/{suffix}"
        return f"/oauth/{provider}/{suffix}"

    def get_oauth_link(
        self,
        organization_id: Union[UUID, str],
        scan_target_id: Optional[Union[UUID, str]] = None,
        scan_target_group_id: Optional[Union[UUID, str]] = None,
    ) -> Dict:
        """Get an OAuth authorization link using the generic endpoint."""
        params = {"organizationId": validate_uuid(organization_id)}
        if scan_target_id is not None:
            params["scanTargetId"] = validate_uuid(scan_target_id)
        if scan_target_group_id is not None:
            params["scanTargetGroupId"] = validate_uuid(scan_target_group_id)
        return self._request_json("GET", "/oauth/link", params=params)

    def get_provider_oauth_link(
        self,
        provider: str,
        organization_id: Union[UUID, str],
        scan_target_id: Optional[Union[UUID, str]] = None,
        scan_target_group_id: Optional[Union[UUID, str]] = None,
        *,
        legacy: bool = False,
    ) -> Dict:
        """Get an OAuth authorization link for a provider and target or group."""
        path = self._oauth_path(provider, "link", legacy)
        params = {"organizationId": validate_uuid(organization_id)}
        if scan_target_id is not None:
            params["scanTargetId"] = validate_uuid(scan_target_id)
        if scan_target_group_id is not None:
            params["scanTargetGroupId"] = validate_uuid(scan_target_group_id)
        if (
            legacy
            and provider not in ("bitbucket", "gitlab")
            and scan_target_id is None
        ):
            raise ValueError("scan_target_id is required for this legacy OAuth link")
        if (
            legacy
            and provider not in ("bitbucket", "gitlab")
            and scan_target_group_id is not None
        ):
            raise ValueError(
                "scan_target_group_id is not supported by this legacy OAuth link"
            )
        return self._request_json("GET", path, params=params)

    def handle_oauth_redirect(
        self,
        provider: str,
        state: str,
        *,
        code: Optional[str] = None,
        error: Optional[str] = None,
        legacy: bool = False,
    ) -> httpx.Response:
        """Call an OAuth callback and return its 301 response without following it.

        Normally the OAuth provider invokes this callback in the user's browser.
        """
        path = self._oauth_path(provider, "redirect", legacy)
        params = {"state": validate_class(state, str)}
        if code is not None:
            params["code"] = validate_class(code, str)
        if error is not None:
            params["error"] = validate_class(error, str)
        try:
            return self._request("GET", path, params=params)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 301:
                raise
            return exc.response
