from __future__ import annotations

from typing import Dict, Iterator, Optional, Union
from uuid import UUID

from zanshinsdk.common.validators import validate_uuid


class _WebhookEndpoints:
    ###################################################
    # Webhooks
    ###################################################

    def _get_organization_webhooks_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/webhooks",
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_organization_webhooks(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_organization_webhooks_page,
            organization_id=organization_id,
            size=size,
        )

    def create_organization_webhook(
        self, organization_id: Union[UUID, str], body: Dict
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/webhooks",
            body=self._body_or_empty(body, required=True),
        )

    def get_organization_webhook(
        self, organization_id: Union[UUID, str], webhook_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/webhooks/{validate_uuid(webhook_id)}",
        )

    def update_organization_webhook(
        self,
        organization_id: Union[UUID, str],
        webhook_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/webhooks/{validate_uuid(webhook_id)}",
            body=self._body_or_empty(body, required=True),
        )

    def delete_organization_webhook(
        self, organization_id: Union[UUID, str], webhook_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "DELETE",
            f"/organizations/{validate_uuid(organization_id)}/webhooks/{validate_uuid(webhook_id)}",
        )

    def get_organization_webhook_metrics(
        self, organization_id: Union[UUID, str], webhook_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/webhooks/{validate_uuid(webhook_id)}/metrics",
        )

    def ping_organization_webhook(
        self, organization_id: Union[UUID, str], webhook_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/webhooks/{validate_uuid(webhook_id)}/ping",
        )
