from __future__ import annotations

from typing import Dict, Iterator, Optional, Union
from uuid import UUID

from zanshinsdk.common.validators import validate_class, validate_uuid


class _BusinessEndpoints:
    def _search_businesses_page(
        self, search_term: str, cursor: Optional[str] = None, size: int = 1000
    ) -> Dict:
        return self._request_json(
            "POST",
            "/businesses/search",
            params=self._page_params(cursor=cursor, size=size),
            body={"searchTerm": validate_class(search_term, str)},
        )

    def iter_businesses(self, search_term: str, size: int = 1000) -> Iterator[Dict]:
        """Search businesses and iterate over the results."""
        return self._paginate(
            self._search_businesses_page, search_term=search_term, size=size
        )

    def get_business(
        self, organization_id: Union[UUID, str], business_id: Union[UUID, str]
    ) -> Dict:
        """Get a business as a follower."""
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/businesses/{validate_uuid(business_id)}",
        )
