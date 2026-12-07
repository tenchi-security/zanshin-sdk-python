from __future__ import annotations

from math import ceil
from typing import Callable, Dict, Iterable, Iterator, Optional, Union
from uuid import UUID

from zanshinsdk.common.enums import Language
from zanshinsdk.common.validators import validate_class, validate_int, validate_uuid


class _AlertHistoryEndpoints:
    def _iter_history_pages(
        self,
        fetch_page: Callable[..., Dict],
        organization_id: Union[UUID, str],
        filter_ids: Optional[Iterable[Union[UUID, str]]],
        page_size: int,
        language: Optional[Language],
        cursor: Optional[str],
    ) -> Iterator[Dict]:
        """Paginate history responses whose cursor lives on the last item."""
        seen_cursors = {cursor}
        while True:
            page = fetch_page(
                organization_id,
                filter_ids,
                page_size=page_size,
                language=language,
                cursor=cursor,
            )
            data = page.get("data", [])
            if len(data) == 0:
                return
            next_cursor = page.get("cursor") or data[-1].get("cursor")
            if not next_cursor or (
                isinstance(next_cursor, str) and not next_cursor.strip()
            ):
                raise ValueError("Invalid alert history continuation cursor")
            if next_cursor in seen_cursors:
                raise ValueError("Repeated pagination cursor")
            seen_cursors.add(next_cursor)
            yield from data
            cursor = next_cursor

    def _get_alerts_history_page(
        self,
        organization_id: Union[UUID, str],
        scan_target_ids: Optional[Iterable[Union[UUID, str]]] = None,
        page_size: int = 100,
        language: Optional[Iterable[Language]] = None,
        cursor: Optional[str] = None,
    ) -> Dict:
        """
        Internal method to retrieve a single page of alerts history from an organization
        :param organization_id: the ID of the organization
        :param scan_target_ids: optional list of scan target IDs to list alerts from, defaults to all
        :param page_size: page size of alerts
        :param language: language the rule will be returned
        :param cursor: Alert Cursor of the last alert consumed, when this value is passed, subsequent alert histories
               will be returned.
        :return: an iterator over the JSON decoded alerts
        :return:
        """
        validate_int(page_size, min_value=1, required=True)
        body = {"organizationId": validate_uuid(organization_id), "pageSize": page_size}

        if scan_target_ids:
            if isinstance(scan_target_ids, str):
                scan_target_ids = [scan_target_ids]
            validate_class(scan_target_ids, Iterable)
            body["scanTargetIds"] = [validate_uuid(x) for x in scan_target_ids]
        if language:
            validate_class(language, Language)
            body["lang"] = language.value
        if cursor:
            body["cursor"] = cursor

        return self._request("POST", "/alerts/history", body=body).json()

    def iter_alerts_history(
        self,
        organization_id: Union[UUID, str],
        scan_target_ids: Optional[Iterable[Union[UUID, str]]] = None,
        page_size: int = 100,
        language: Optional[Language] = None,
        cursor: Optional[str] = None,
    ) -> Iterator[Dict]:
        """
        Iterates over the alert's history of an organization by loading them, transparently paginating on the API.
        <https://api.zanshin.tenchisecurity.com/#operation/listAllAlertsHistory>
        :param organization_id: the ID of the organization
        :param scan_target_ids: optional list of scan target IDs to list alerts from, defaults to all
        :param page_size: the number of alerts to load from the API at a time
        :param language: language the rule will be returned.
        :param cursor: Alert Cursor of the last alert consumed, when this value is passed, subsequent alert histories
               will be returned.
        :return: an iterator over the JSON decoded alerts
        """

        yield from self._iter_history_pages(
            self._get_alerts_history_page,
            organization_id,
            scan_target_ids,
            page_size,
            language,
            cursor,
        )

    def _get_alerts_following_history_page(
        self,
        organization_id: Union[UUID, str],
        following_ids: Optional[Iterable[Union[UUID, str]]] = None,
        page_size: int = 100,
        language: Optional[Language] = None,
        cursor: Optional[str] = None,
    ) -> Dict:
        """
        Internal method to retrieve a single page of alerts history from an organization
        :param organization_id: the ID of the organization
        :param following_ids: optional list of IDs of organizations you are following to list alerts from, defaults to
               all
        :param page_size: page size of alerts
        :param language: language the rule will be returned
        :param cursor: Alert Cursor of the last alert consumed, when this value is passed, subsequent alert histories
               will be returned.
        :return: an iterator over the JSON decoded alerts
        :return:
        """
        validate_int(page_size, min_value=1, required=True)
        body = {"organizationId": validate_uuid(organization_id), "pageSize": page_size}

        if following_ids:
            if isinstance(following_ids, str):
                following_ids = [following_ids]
            validate_class(following_ids, Iterable)
            body["followingIds"] = [validate_uuid(x) for x in following_ids]
        if language:
            validate_class(language, Language)
            body["lang"] = language.value
        if cursor:
            body["cursor"] = cursor

        return self._request("POST", "/alerts/history/following", body=body).json()

    def iter_alerts_following_history(
        self,
        organization_id: Union[UUID, str],
        following_ids: Optional[Iterable[Union[UUID, str]]] = None,
        page_size: int = 100,
        language: Optional[Language] = None,
        cursor: Optional[str] = None,
    ) -> Iterator[Dict]:
        """
        Iterates over the alert's history of an organization by loading them, transparently paginating on the API
        <https://api.zanshin.tenchisecurity.com/#operation/listAllAlertsHistoryFollowing>
        :param organization_id: the ID of the organization
        :param following_ids: optional list of IDs of organizations you are following to list alerts from, defaults to
               all
        :param page_size: the number of alerts to load from the API at a time
        :param language: language the rule will be returned. Ignored when historical is enabled
        :param cursor: Alert Cursor of the last alert consumed, when this value is passed, subsequent alert histories
               will be returned
        :return: an iterator over the JSON decoded alerts
        """
        yield from self._iter_history_pages(
            self._get_alerts_following_history_page,
            organization_id,
            following_ids,
            page_size,
            language,
            cursor,
        )

    def _get_alert_history_page(
        self,
        alert_id: Union[UUID, str],
        page: Optional[int] = 1,
        page_size: Optional[int] = 100,
        cursor: Optional[str] = None,
    ) -> Dict:
        validate_int(page, min_value=1, required=True)
        validate_int(page_size, min_value=1, max_value=1000, required=True)
        params = {"page": page, "size": page_size}
        if cursor is not None:
            params["cursor"] = validate_class(cursor, str)
        return self._request(
            "GET", f"/alerts/{validate_uuid(alert_id)}/history", params=params
        ).json()

    def iter_alert_history(
        self,
        alert_id: Union[UUID, str],
        page_size: Optional[int] = 100,
    ) -> Iterator[Dict]:
        """
        Iterates over the history of an alert.
        <https://api.zanshin.tenchisecurity.com/#operation/listAllAlertHistory>
        :param alert_id: the ID of the alert
        :return:
        """

        page = self._get_alert_history_page(
            alert_id=alert_id, page_size=page_size, page=1
        )

        if page.get("cursor") is not None and page["cursor"] != "":

            def fetch_cursor_page(size, cursor=None):
                if cursor is None:
                    return page
                return self._get_alert_history_page(
                    alert_id=alert_id, page_size=size, page=1, cursor=cursor
                )

            yield from self._paginate(fetch_cursor_page, size=page_size)
            return

        yield from page.get("data", [])
        for page_number in range(
            2, int(ceil(page.get("total", 0) / float(page_size))) + 1
        ):
            page = self._get_alert_history_page(
                alert_id=alert_id, page_size=page_size, page=page_number
            )
            yield from page.get("data", [])
