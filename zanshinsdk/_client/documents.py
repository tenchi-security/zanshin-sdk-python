from __future__ import annotations

from typing import Dict, Iterator, Optional, Union
from uuid import UUID

import httpx

from zanshinsdk.common.validators import validate_uuid


class _DocumentEndpoints:
    ###################################################
    # Attachments
    ###################################################

    def create_attachment(self, body: Dict) -> Dict:
        return self._request_json(
            "POST", "/attachments", body=self._body_or_empty(body, required=True)
        )

    def get_attachment(self, attachment_id: Union[UUID, str]) -> Dict:
        return self._request_json("GET", f"/attachments/{validate_uuid(attachment_id)}")

    def get_attachment_summary(self, attachment_id: Union[UUID, str]) -> Dict:
        """Get the AI-generated summary of an attachment."""
        return self._request_json(
            "GET", f"/attachments/{validate_uuid(attachment_id)}/summary"
        )

    def create_attachment_deprecated(self, body: Dict) -> Dict:
        return self._request_json(
            "POST", "/attachment", body=self._body_or_empty(body, required=True)
        )

    def get_attachment_deprecated(self, attachment_id: Union[UUID, str]) -> Dict:
        return self._request_json("GET", f"/attachment/{validate_uuid(attachment_id)}")

    ###################################################
    # Documents
    ###################################################

    def _get_documents_page(
        self, cursor: Optional[str] = None, size: int = 1000
    ) -> Dict:
        return self._request_json(
            "GET", "/me/documents", params=self._page_params(cursor=cursor, size=size)
        )

    def iter_documents(self, size: int = 1000) -> Iterator[Dict]:
        return self._paginate(self._get_documents_page, size=size)

    def create_document(self, organization_id: Union[UUID, str], body: Dict) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/documents",
            body=self._body_or_empty(body, required=True),
        )

    def get_document(self, document_id: Union[UUID, str]) -> Dict:
        return self._request_json("GET", f"/me/documents/{validate_uuid(document_id)}")

    def download_document(self, document_id: Union[UUID, str]) -> httpx.Response:
        return self._request(
            "GET", f"/me/documents/{validate_uuid(document_id)}/download"
        )

    def delete_document(self, document_id: Union[UUID, str]) -> Dict:
        return self._request_json(
            "DELETE", f"/me/documents/{validate_uuid(document_id)}"
        )
