from __future__ import annotations

from typing import Dict, Iterator, Optional, Union
from uuid import UUID

from zanshinsdk.common.validators import validate_uuid


class _IncidentEndpoints:
    def _get_incidents_page(
        self,
        organization_id: Union[UUID, str],
        body: Dict,
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/incidents",
            params=self._page_params(cursor=cursor, size=size),
            body=self._body_or_empty(body, required=True),
        )

    def iter_incidents(
        self, organization_id: Union[UUID, str], body: Dict, size: int = 1000
    ) -> Iterator[Dict]:
        """Iterate over incidents matching the supplied API filter."""
        return self._paginate(
            self._get_incidents_page,
            organization_id=organization_id,
            body=body,
            size=size,
        )

    def get_incident(
        self, organization_id: Union[UUID, str], incident_id: Union[UUID, str]
    ) -> Dict:
        """Get an organization's incident."""
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/incidents/{validate_uuid(incident_id)}",
        )

    def update_incident(
        self,
        organization_id: Union[UUID, str],
        incident_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        """Update an incident's status and containment evidence."""
        return self._request_json(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/incidents/{validate_uuid(incident_id)}",
            body=self._body_or_empty(body, required=True),
        )

    def _get_following_incidents_page(
        self,
        organization_id: Union[UUID, str],
        body: Dict,
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followings/incidents",
            params=self._page_params(cursor=cursor, size=size),
            body=self._body_or_empty(body, required=True),
        )

    def iter_following_incidents(
        self, organization_id: Union[UUID, str], body: Dict, size: int = 1000
    ) -> Iterator[Dict]:
        """Iterate over incidents from followed organizations."""
        return self._paginate(
            self._get_following_incidents_page,
            organization_id=organization_id,
            body=body,
            size=size,
        )

    def _get_following_organization_incidents_page(
        self,
        organization_id: Union[UUID, str],
        following_id: Union[UUID, str],
        body: Dict,
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followings/"
            f"{validate_uuid(following_id)}/incidents",
            params=self._page_params(cursor=cursor, size=size),
            body=self._body_or_empty(body, required=True),
        )

    def iter_following_organization_incidents(
        self,
        organization_id: Union[UUID, str],
        following_id: Union[UUID, str],
        body: Dict,
        size: int = 1000,
    ) -> Iterator[Dict]:
        """Iterate over incidents for one followed organization."""
        return self._paginate(
            self._get_following_organization_incidents_page,
            organization_id=organization_id,
            following_id=following_id,
            body=body,
            size=size,
        )

    def get_following_incident(
        self,
        organization_id: Union[UUID, str],
        following_id: Union[UUID, str],
        incident_id: Union[UUID, str],
    ) -> Dict:
        """Get an incident belonging to a followed organization."""
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/followings/"
            f"{validate_uuid(following_id)}/incidents/{validate_uuid(incident_id)}",
        )
