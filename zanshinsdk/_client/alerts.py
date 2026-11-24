from __future__ import annotations

from typing import Dict, Iterable, Iterator, Optional, Union
from uuid import UUID
from warnings import warn

from zanshinsdk.common.enums import (
    AlertOrder,
    AlertSeverity,
    AlertState,
    GroupedAlertOrder,
    Language,
    SortOrder,
)
from zanshinsdk.common.validators import (
    validate_base_alert_filter,
    validate_class,
    validate_int,
    validate_uuid,
)


class _AlertEndpoints:
    ###################################################
    # Alerts
    ###################################################

    def _get_alerts_page(
        self,
        organization_id: Union[UUID, str],
        scan_target_ids: Optional[Iterable[Union[UUID, str]]] = None,
        scan_target_tags: Optional[Iterable[str]] = None,
        include_empty_scan_target_tags: Optional[bool] = None,
        rules: Optional[Iterable[str]] = None,
        states: Optional[Iterable[AlertState]] = None,
        severities: Optional[Iterable[AlertSeverity]] = None,
        lang: Optional[Language] = None,
        opened_at_start: Optional[str] = None,
        opened_at_end: Optional[str] = None,
        resolved_at_start: Optional[str] = None,
        resolved_at_end: Optional[str] = None,
        created_at_start: Optional[str] = None,
        created_at_end: Optional[str] = None,
        updated_at_start: Optional[str] = None,
        updated_at_end: Optional[str] = None,
        search: Optional[str] = None,
        cursor: Optional[str] = None,
        order: Optional[AlertOrder] = None,
        sort: Optional[SortOrder] = None,
        size: Optional[int] = None,
    ) -> Dict:
        """
        Internal method to retrieve a single page of alerts from an organization
        :param organization_id: the ID of the organization
        :param scan_target_ids: optional list of scan target IDs to list alerts from, defaults to all
        :param scan_target_tags: optional list of scan target tags to list alerts from
        :param include_empty_scan_target_tags: optional boolean to include scan targets without tags
        :param rules: list of rules to filter alerts, not passing the field will fetch all
        :param states: optional list of states to filter returned alerts, defaults to all
        :param severities: optional list of severities to filter returned alerts, defaults to all
        :param lang: language the rule will be returned. Ignored when historical is enabled
        :param opened_at_start: Search alerts by opened date - greater or equals than
        :param opened_at_end: Search alerts by opened date - less or equals than
        :param resolved_at_start: Search alerts by resolved date - greater or equals than
        :param resolved_at_end: Search alerts by resolved date - less or equals than
        :param created_at_start: Search alerts by creation date - greater or equals than
        :param created_at_end: Search alerts by creation date - less or equals than
        :param updated_at_start: Search alerts by update date - greater or equals than
        :param updated_at_end: Search alerts by update date - less or equals than
        :param cursor: Cursor of the last alert consumed, when this value is passed, subsequent alert histories will be returned.
        :param order: Sort order to use (ascending or descending)
        :param sort: Which field to sort on
        :return: a JSON decoded alerts
        :return:
        """
        params = self._page_params(cursor=cursor, size=size)
        body = validate_base_alert_filter(
            body={},
            rules=rules,
            states=states,
            severities=severities,
            search=search,
            lang=lang,
            opened_at_start=opened_at_start,
            opened_at_end=opened_at_end,
            resolved_at_start=resolved_at_start,
            resolved_at_end=resolved_at_end,
            created_at_start=created_at_start,
            created_at_end=created_at_end,
            updated_at_start=updated_at_start,
            updated_at_end=updated_at_end,
            order=order,
            sort=sort,
        )
        if scan_target_ids:
            if isinstance(scan_target_ids, str):
                scan_target_ids = [scan_target_ids]
            validate_class(scan_target_ids, Iterable)
            body["scanTargetIds"] = [validate_uuid(x) for x in scan_target_ids]
        if scan_target_tags:
            if isinstance(scan_target_tags, str):
                scan_target_tags = [scan_target_tags]
            validate_class(scan_target_tags, Iterable)
            body["scanTargetTags"] = [validate_class(x, str) for x in scan_target_tags]
        if include_empty_scan_target_tags is not None:
            validate_class(include_empty_scan_target_tags, bool)
            body["includeEmptyScanTargetTags"] = include_empty_scan_target_tags
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/alerts",
            body=body,
            params=params,
        ).json()

    def iter_alerts(
        self,
        organization_id: Union[UUID, str],
        scan_target_ids: Optional[Iterable[Union[UUID, str]]] = None,
        scan_target_tags: Optional[Iterable[str]] = None,
        include_empty_scan_target_tags: Optional[bool] = None,
        rules: Optional[Iterable[str]] = None,
        states: Optional[Iterable[AlertState]] = None,
        severities: Optional[Iterable[AlertSeverity]] = None,
        lang: Optional[Language] = None,
        opened_at_start: Optional[str] = None,
        opened_at_end: Optional[str] = None,
        resolved_at_start: Optional[str] = None,
        resolved_at_end: Optional[str] = None,
        created_at_start: Optional[str] = None,
        created_at_end: Optional[str] = None,
        updated_at_start: Optional[str] = None,
        updated_at_end: Optional[str] = None,
        search: Optional[str] = None,
        cursor: Optional[str] = None,
        order: Optional[AlertOrder] = None,
        sort: Optional[SortOrder] = None,
        size: Optional[int] = 1000,
        *,
        page_size: Optional[int] = None,
    ) -> Iterator[Dict]:
        """
        Iterates over the alerts of an organization by loading them, transparently paginating on the API
        :param organization_id: the ID of the organization
        :param scan_target_ids: optional list of scan target IDs to list alerts from, defaults to all
        :param scan_target_tags: optional list of scan target tags to list alerts from
        :param include_empty_scan_target_tags: optional boolean to include scan targets without tags
        :param rules: list of rules to filter alerts, not passing the field will fetch all
        :param states: optional list of states to filter returned alerts, defaults to all
        :param severities: optional list of severities to filter returned alerts, defaults to all
        :param lang: language the rule will be returned. Ignored when historical is enabled
        :param opened_at_start: Search alerts by opened date - greater or equals than
        :param opened_at_end: Search alerts by opened date - less or equals than
        :param resolved_at_start: Search alerts by resolved date - greater or equals than
        :param resolved_at_end: Search alerts by resolved date - less or equals than
        :param created_at_start: Search alerts by creation date - greater or equals than
        :param created_at_end: Search alerts by creation date - less or equals than
        :param updated_at_start: Search alerts by update date - greater or equals than
        :param updated_at_end: Search alerts by update date - less or equals than
        :param cursor: Cursor of the last alert consumed, when this value is passed, subsequent alert histories will be returned.
        :param order: Sort order to use (ascending or descending)
        :param sort: Which field to sort on
        :param size: Page size of alerts
        :param page_size: Deprecated alias for size; conflicting nondefault values are rejected
        :return: an iterator over the JSON decoded alerts
        """
        if page_size is not None:
            if size != 1000 and size != page_size:
                raise ValueError("size and page_size must not conflict")
            warn(
                "page_size is deprecated; use size instead",
                DeprecationWarning,
                stacklevel=2,
            )
            size = page_size
        return self._paginate(
            self._get_alerts_page,
            size=size,
            organization_id=organization_id,
            scan_target_ids=scan_target_ids,
            scan_target_tags=scan_target_tags,
            include_empty_scan_target_tags=include_empty_scan_target_tags,
            rules=rules,
            states=states,
            severities=severities,
            lang=lang,
            opened_at_start=opened_at_start,
            opened_at_end=opened_at_end,
            resolved_at_start=resolved_at_start,
            resolved_at_end=resolved_at_end,
            created_at_start=created_at_start,
            created_at_end=created_at_end,
            updated_at_start=updated_at_start,
            updated_at_end=updated_at_end,
            search=search,
            cursor=cursor,
            order=order,
            sort=sort,
        )

    def _get_following_alerts_page(
        self,
        organization_id: Union[UUID, str],
        following_ids: Optional[Iterable[Union[UUID, str]]] = None,
        following_tags: Optional[Iterable[str]] = None,
        include_empty_following_tags: Optional[bool] = None,
        rules: Optional[Iterable[str]] = None,
        states: Optional[Iterable[AlertState]] = None,
        severities: Optional[Iterable[AlertSeverity]] = None,
        lang: Optional[Language] = None,
        opened_at_start: Optional[str] = None,
        opened_at_end: Optional[str] = None,
        resolved_at_start: Optional[str] = None,
        resolved_at_end: Optional[str] = None,
        created_at_start: Optional[str] = None,
        created_at_end: Optional[str] = None,
        updated_at_start: Optional[str] = None,
        updated_at_end: Optional[str] = None,
        search: Optional[str] = None,
        cursor: Optional[str] = None,
        order: Optional[AlertOrder] = None,
        sort: Optional[SortOrder] = None,
        size: int = 100,
    ) -> Dict:
        """
        Internal method to retrieve a single page of alerts from organizations being followed
        :param organization_id: the ID of the organization
        :param following_ids: optional list of scan target IDs to list alerts from, defaults to all
        :param following_tags: optional boolean to include followings without tags
        :param include_empty_following_tags: optional boolean to include followings without tags
        :param rules: list of rules to filter alerts, not passing the field will fetch all
        :param states: optional list of states to filter returned alerts, defaults to all
        :param severities: optional list of severities to filter returned alerts, defaults to all
        :param lang: language the rule will be returned. Ignored when historical is enabled
        :param opened_at_start: Search alerts by opened date - greater or equals than
        :param opened_at_end: Search alerts by opened date - less or equals than
        :param resolved_at_start: Search alerts by resolved date - greater or equals than
        :param resolved_at_end: Search alerts by resolved date - less or equals than
        :param created_at_start: Search alerts by creation date - greater or equals than
        :param created_at_end: Search alerts by creation date - less or equals than
        :param updated_at_start: Search alerts by update date - greater or equals than
        :param updated_at_end: Search alerts by update date - less or equals than
        :param cursor: Cursor of the last alert consumed, when this value is passed, subsequent alert histories will be returned.
        :param order: Sort order to use based on alert order opts
        :param sort: Which field to sort on
        :return: a JSON decoded following alerts
        """
        params = self._page_params(cursor=cursor, size=size)
        body = validate_base_alert_filter(
            body={},
            rules=rules,
            states=states,
            severities=severities,
            search=search,
            lang=lang,
            opened_at_start=opened_at_start,
            opened_at_end=opened_at_end,
            resolved_at_start=resolved_at_start,
            resolved_at_end=resolved_at_end,
            created_at_start=created_at_start,
            created_at_end=created_at_end,
            updated_at_start=updated_at_start,
            updated_at_end=updated_at_end,
            order=order,
            sort=sort,
        )
        if following_ids:
            if isinstance(following_ids, str):
                following_ids = [following_ids]
            validate_class(following_ids, Iterable)
            body["followingIds"] = [validate_uuid(x) for x in following_ids]
        if following_tags:
            if isinstance(following_tags, str):
                following_tags = [following_tags]
            validate_class(following_tags, Iterable)
            body["followingTags"] = [validate_class(x, str) for x in following_tags]
        if include_empty_following_tags is not None:
            validate_class(include_empty_following_tags, bool)
            body["includeEmptyFollowingTags"] = include_empty_following_tags
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followings/alerts",
            body=body,
            params=params,
        ).json()

    def iter_following_alerts(
        self,
        organization_id: Union[UUID, str],
        following_ids: Optional[Iterable[Union[UUID, str]]] = None,
        following_tags: Optional[Iterable[str]] = None,
        include_empty_following_tags: Optional[bool] = None,
        rules: Optional[Iterable[str]] = None,
        states: Optional[Iterable[AlertState]] = None,
        severities: Optional[Iterable[AlertSeverity]] = None,
        lang: Optional[Language] = None,
        opened_at_start: Optional[str] = None,
        opened_at_end: Optional[str] = None,
        resolved_at_start: Optional[str] = None,
        resolved_at_end: Optional[str] = None,
        created_at_start: Optional[str] = None,
        created_at_end: Optional[str] = None,
        updated_at_start: Optional[str] = None,
        updated_at_end: Optional[str] = None,
        search: Optional[str] = None,
        cursor: Optional[str] = None,
        order: Optional[AlertOrder] = None,
        sort: Optional[SortOrder] = None,
        size: int = 100,
        *,
        page_size: Optional[int] = None,
    ) -> Iterator[Dict]:
        """
        Iterates over the following alerts from organizations being followed by transparently paginating on the API.
        :param organization_id: the ID of the organization
        :param following_ids: optional list of scan target IDs to list alerts from, defaults to all
        :param following_tags: optional boolean to include followings without tags
        :param include_empty_following_tags: optional boolean to include followings without tags
        :param rules: list of rules to filter alerts, not passing the field will fetch all
        :param states: optional list of states to filter returned alerts, defaults to all
        :param severities: optional list of severities to filter returned alerts, defaults to all
        :param lang: language the rule will be returned. Ignored when historical is enabled
        :param opened_at_start: Search alerts by opened date - greater or equals than
        :param opened_at_end: Search alerts by opened date - less or equals than
        :param resolved_at_start: Search alerts by resolved date - greater or equals than
        :param resolved_at_end: Search alerts by resolved date - less or equals than
        :param created_at_start: Search alerts by creation date - greater or equals than
        :param created_at_end: Search alerts by creation date - less or equals than
        :param updated_at_start: Search alerts by update date - greater or equals than
        :param updated_at_end: Search alerts by update date - less or equals than
        :param cursor: Cursor of the last alert consumed, when this value is passed, subsequent alert histories will be returned.
        :param order: Sort order to use based od alert order opts
        :param sort: Which field to sort on
        :param size: Page size of alerts
        :param page_size: Deprecated alias for size; conflicting nondefault values are rejected
        :return: an iterator over the JSON decoded alerts
        """
        if page_size is not None:
            if size != 100 and size != page_size:
                raise ValueError("size and page_size must not conflict")
            warn(
                "page_size is deprecated; use size instead",
                DeprecationWarning,
                stacklevel=2,
            )
            size = page_size
        return self._paginate(
            self._get_following_alerts_page,
            size=size,
            organization_id=organization_id,
            following_ids=following_ids,
            following_tags=following_tags,
            include_empty_following_tags=include_empty_following_tags,
            rules=rules,
            states=states,
            severities=severities,
            lang=lang,
            opened_at_start=opened_at_start,
            opened_at_end=opened_at_end,
            resolved_at_start=resolved_at_start,
            resolved_at_end=resolved_at_end,
            created_at_start=created_at_start,
            created_at_end=created_at_end,
            updated_at_start=updated_at_start,
            updated_at_end=updated_at_end,
            search=search,
            cursor=cursor,
            order=order,
            sort=sort,
        )

    def _get_grouped_alerts_page(
        self,
        organization_id: Union[UUID, str],
        scan_target_ids: Optional[Iterable[Union[UUID, str]]] = None,
        scan_target_tags: Optional[Iterable[str]] = None,
        include_empty_scan_target_tags: Optional[bool] = None,
        rules: Optional[Iterable[str]] = None,
        states: Optional[Iterable[AlertState]] = None,
        severities: Optional[Iterable[AlertSeverity]] = None,
        lang: Optional[Language] = None,
        opened_at_start: Optional[str] = None,
        opened_at_end: Optional[str] = None,
        resolved_at_start: Optional[str] = None,
        resolved_at_end: Optional[str] = None,
        created_at_start: Optional[str] = None,
        created_at_end: Optional[str] = None,
        updated_at_start: Optional[str] = None,
        updated_at_end: Optional[str] = None,
        search: Optional[str] = None,
        cursor: Optional[str] = None,
        size: Optional[int] = 100,
        order: Optional[GroupedAlertOrder] = None,
        sort: Optional[SortOrder] = None,
    ) -> Dict:
        """
        Internal method to retrieve a single page of alerts from an organization
        :param organization_id: the ID of the organization
        :param scan_target_ids: optional list of scan target IDs to list alerts from, defaults to all
        :param states: optional list of states to filter returned alerts, defaults to all
        :param severities: optional list of severities to filter returned alerts, defaults to all
        :param page: page number, starting from 1
        :param page_size: page size of alerts
        :param language: language to use for the returned rules
        :param search: Search string to find in alerts
        :param order: Sort order to use (ascending or descending)
        :param sort: Which field to sort on

        :return:
        """
        body = validate_base_alert_filter(
            body={},
            rules=rules,
            states=states,
            severities=severities,
            search=search,
            lang=lang,
            opened_at_start=opened_at_start,
            opened_at_end=opened_at_end,
            resolved_at_start=resolved_at_start,
            resolved_at_end=resolved_at_end,
            created_at_start=created_at_start,
            created_at_end=created_at_end,
            updated_at_start=updated_at_start,
            updated_at_end=updated_at_end,
            sort=sort,
        )
        params = {}
        if size:
            validate_int(size, min_value=1, required=True)
            params["size"] = size
        if order:
            validate_class(order, GroupedAlertOrder)
            body["order"] = order.value
        if cursor:
            validate_class(cursor, str)
            params["cursor"] = cursor
        if scan_target_ids:
            if isinstance(scan_target_ids, str):
                scan_target_ids = [scan_target_ids]
            validate_class(scan_target_ids, Iterable)
            body["scanTargetIds"] = [validate_uuid(x) for x in scan_target_ids]
        if scan_target_tags:
            if isinstance(scan_target_tags, str):
                scan_target_tags = [scan_target_tags]
            validate_class(scan_target_tags, Iterable)
            body["scanTargetTags"] = [validate_class(x, str) for x in scan_target_tags]
        if include_empty_scan_target_tags is not None:
            validate_class(include_empty_scan_target_tags, bool)
            body["includeEmptyScanTargetTags"] = include_empty_scan_target_tags
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/alerts/rules",
            body=body,
            params=params,
        ).json()

    def iter_grouped_alerts(
        self,
        organization_id: Union[UUID, str],
        scan_target_ids: Optional[Iterable[Union[UUID, str]]] = None,
        scan_target_tags: Optional[Iterable[str]] = None,
        include_empty_scan_target_tags: Optional[bool] = None,
        rules: Optional[Iterable[str]] = None,
        states: Optional[Iterable[AlertState]] = None,
        severities: Optional[Iterable[AlertSeverity]] = None,
        lang: Optional[Language] = None,
        opened_at_start: Optional[str] = None,
        opened_at_end: Optional[str] = None,
        resolved_at_start: Optional[str] = None,
        resolved_at_end: Optional[str] = None,
        created_at_start: Optional[str] = None,
        created_at_end: Optional[str] = None,
        updated_at_start: Optional[str] = None,
        updated_at_end: Optional[str] = None,
        search: Optional[str] = None,
        cursor: Optional[str] = None,
        size: Optional[int] = 100,
        order: Optional[GroupedAlertOrder] = None,
        sort: Optional[SortOrder] = None,
    ) -> Iterator[Dict]:
        """
        Iterates over the grouped alerts of an organization by loading them, transparently paginating on the API.
        <https://api.zanshin.tenchisecurity.com/#operation/listAllAlertRules>
        :param organization_id: the ID of the organization
        :param scan_target_ids: optional list of scan target IDs to list alerts from, defaults to all
        :param scan_target_tags: optional list of scan target tags to list alerts from
        :param include_empty_scan_target_tags: optional boolean to include scan targets without tags
        :param rules: list of rules to filter alerts, not passing the field will fetch all
        :param states: optional list of states to filter returned alerts, defaults to all
        :param severities: optional list of severities to filter returned alerts, defaults to all
        :param lang: language the rule will be returned. Ignored when historical is enabled
        :param opened_at_start: Search alerts by opened date - greater or equals than
        :param opened_at_end: Search alerts by opened date - less or equals than
        :param resolved_at_start: Search alerts by resolved date - greater or equals than
        :param resolved_at_end: Search alerts by resolved date - less or equals than
        :param created_at_start: Search alerts by creation date - greater or equals than
        :param created_at_end: Search alerts by creation date - less or equals than
        :param updated_at_start: Search alerts by update date - greater or equals than
        :param updated_at_end: Search alerts by update date - less or equals than
        :param cursor: Cursor of the last alert consumed, when this value is passed, subsequent alert histories will be returned.
        :param order: Sort order to use (ascending or descending)
        :param sort: Which field to sort on
        :return: an iterator over the JSON decoded alerts
        """
        return self._paginate(
            self._get_grouped_alerts_page,
            size=size,
            organization_id=organization_id,
            scan_target_ids=scan_target_ids,
            scan_target_tags=scan_target_tags,
            include_empty_scan_target_tags=include_empty_scan_target_tags,
            rules=rules,
            states=states,
            severities=severities,
            lang=lang,
            opened_at_start=opened_at_start,
            opened_at_end=opened_at_end,
            resolved_at_start=resolved_at_start,
            resolved_at_end=resolved_at_end,
            created_at_start=created_at_start,
            created_at_end=created_at_end,
            updated_at_start=updated_at_start,
            updated_at_end=updated_at_end,
            search=search,
            cursor=cursor,
            order=order,
            sort=sort,
        )

    def _get_grouped_following_alerts_page(
        self,
        organization_id: Union[UUID, str],
        following_ids: Optional[Iterable[Union[UUID, str]]] = None,
        following_tags: Optional[Iterable[str]] = None,
        include_empty_following_tags: Optional[bool] = None,
        rules: Optional[Iterable[str]] = None,
        states: Optional[Iterable[AlertState]] = None,
        severities: Optional[Iterable[AlertSeverity]] = None,
        lang: Optional[Language] = None,
        opened_at_start: Optional[str] = None,
        opened_at_end: Optional[str] = None,
        resolved_at_start: Optional[str] = None,
        resolved_at_end: Optional[str] = None,
        created_at_start: Optional[str] = None,
        created_at_end: Optional[str] = None,
        updated_at_start: Optional[str] = None,
        updated_at_end: Optional[str] = None,
        search: Optional[str] = None,
        cursor: Optional[str] = None,
        size: Optional[int] = 100,
        order: Optional[GroupedAlertOrder] = None,
        sort: Optional[SortOrder] = None,
    ) -> Dict:
        """
        Internal method to retrieve a single page of alerts from organizations being followed
        :param organization_id: the ID of the organization
        :param following_ids: optional list of scan target IDs to list alerts from, defaults to all
        :param following_tags: optional boolean to include followings without tags
        :param include_empty_following_tags: optional boolean to include followings without tags
        :param rules: list of rules to filter alerts, not passing the field will fetch all
        :param states: optional list of states to filter returned alerts, defaults to all
        :param severities: optional list of severities to filter returned alerts, defaults to all
        :param lang: language the rule will be returned. Ignored when historical is enabled
        :param opened_at_start: Search alerts by opened date - greater or equals than
        :param opened_at_end: Search alerts by opened date - less or equals than
        :param resolved_at_start: Search alerts by resolved date - greater or equals than
        :param resolved_at_end: Search alerts by resolved date - less or equals than
        :param created_at_start: Search alerts by creation date - greater or equals than
        :param created_at_end: Search alerts by creation date - less or equals than
        :param updated_at_start: Search alerts by update date - greater or equals than
        :param updated_at_end: Search alerts by update date - less or equals than
        :param cursor: Cursor of the last alert consumed, when this value is passed, subsequent alert histories will be returned.
        :param order: Sort order to use (ascending or descending)
        :param cursor: Cursor of the last alert consumed, when this value is passed, subsequent alert histories will be returned.
        :param sort: Which field to sort on
        :return: the decoded JSON response from the API
        """
        body = validate_base_alert_filter(
            body={},
            rules=rules,
            states=states,
            severities=severities,
            search=search,
            lang=lang,
            opened_at_start=opened_at_start,
            opened_at_end=opened_at_end,
            resolved_at_start=resolved_at_start,
            resolved_at_end=resolved_at_end,
            created_at_start=created_at_start,
            created_at_end=created_at_end,
            updated_at_start=updated_at_start,
            updated_at_end=updated_at_end,
            sort=sort,
        )
        params = {
            "size": size,
        }
        if order:
            validate_class(order, GroupedAlertOrder)
            body["order"] = order.value
        if cursor:
            validate_class(cursor, str)
            params["cursor"] = cursor
        if following_ids:
            if isinstance(following_ids, str):
                following_ids = [following_ids]
            validate_class(following_ids, Iterable)
            body["followingIds"] = [validate_uuid(x) for x in following_ids]
        if following_tags:
            if isinstance(following_tags, str):
                following_tags = [following_tags]
            validate_class(following_tags, Iterable)
            body["followingTags"] = [validate_class(x, str) for x in following_tags]
        if include_empty_following_tags is not None:
            validate_class(include_empty_following_tags, bool)
            body["includeEmptyFollowingTags"] = include_empty_following_tags
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followings/alerts/rules",
            body=body,
            params=params,
        ).json()

    def iter_grouped_following_alerts(
        self,
        organization_id: Union[UUID, str],
        following_ids: Optional[Iterable[Union[UUID, str]]] = None,
        following_tags: Optional[Iterable[str]] = None,
        include_empty_following_tags: Optional[bool] = None,
        rules: Optional[Iterable[str]] = None,
        states: Optional[Iterable[AlertState]] = None,
        severities: Optional[Iterable[AlertSeverity]] = None,
        lang: Optional[Language] = None,
        opened_at_start: Optional[str] = None,
        opened_at_end: Optional[str] = None,
        resolved_at_start: Optional[str] = None,
        resolved_at_end: Optional[str] = None,
        created_at_start: Optional[str] = None,
        created_at_end: Optional[str] = None,
        updated_at_start: Optional[str] = None,
        updated_at_end: Optional[str] = None,
        search: Optional[str] = None,
        cursor: Optional[str] = None,
        size: Optional[int] = 100,
        order: Optional[GroupedAlertOrder] = None,
        sort: Optional[SortOrder] = None,
    ) -> Iterator[Dict]:
        """
        Iterates over the grouped following alerts from organizations being followed by transparently paginating on the API.
        :param organization_id: the ID of the organization
        :param following_ids: optional list of scan target IDs to list alerts from, defaults to all
        :param following_tags: optional boolean to include followings without tags
        :param include_empty_following_tags: optional boolean to include followings without tags
        :param rules: list of rules to filter alerts, not passing the field will fetch all
        :param states: optional list of states to filter returned alerts, defaults to all
        :param severities: optional list of severities to filter returned alerts, defaults to all
        :param lang: language the rule will be returned. Ignored when historical is enabled
        :param opened_at_start: Search alerts by opened date - greater or equals than
        :param opened_at_end: Search alerts by opened date - less or equals than
        :param resolved_at_start: Search alerts by resolved date - greater or equals than
        :param resolved_at_end: Search alerts by resolved date - less or equals than
        :param created_at_start: Search alerts by creation date - greater or equals than
        :param created_at_end: Search alerts by creation date - less or equals than
        :param updated_at_start: Search alerts by update date - greater or equals than
        :param updated_at_end: Search alerts by update date - less or equals than
        :param cursor: Cursor of the last alert consumed, when this value is passed, subsequent alert histories will be returned.
        :param order: Sort order to use (ascending or descending)
        :param cursor: Cursor of the last alert consumed, when this value is passed, subsequent alert histories will be returned.
        :param sort: Which field to sort on
        """
        return self._paginate(
            self._get_grouped_following_alerts_page,
            size=size,
            organization_id=organization_id,
            following_ids=following_ids,
            following_tags=following_tags,
            include_empty_following_tags=include_empty_following_tags,
            rules=rules,
            states=states,
            severities=severities,
            lang=lang,
            opened_at_start=opened_at_start,
            opened_at_end=opened_at_end,
            resolved_at_start=resolved_at_start,
            resolved_at_end=resolved_at_end,
            created_at_start=created_at_start,
            created_at_end=created_at_end,
            updated_at_start=updated_at_start,
            updated_at_end=updated_at_end,
            search=search,
            cursor=cursor,
            order=order,
            sort=sort,
        )

    def get_alert(self, alert_id: Union[UUID, str]) -> Dict:
        """
        Returns the detailed object that describes an alert.
        <https://api.zanshin.tenchisecurity.com/#operation/getAlertById>
        :param alert_id: the ID of the alert
        :return: the decoded JSON object returned by the API
        """
        return self._request("GET", f"/alerts/{validate_uuid(alert_id)}").json()

    def _get_alert_comment_page(
        self,
        alert_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: Optional[int] = 100,
    ) -> Dict:
        validate_int(size, min_value=1, required=True)
        params = {"size": size}
        if cursor:
            params["cursor"] = cursor
        return self._request(
            "GET", f"/alerts/{validate_uuid(alert_id)}/comments", params=params
        ).json()

    def iter_alert_comments(
        self,
        alert_id: Union[UUID, str],
        size: Optional[int] = 100,
    ) -> Iterator[Dict]:
        """
        Iterates over the comment of an alert.
        <https://api.zanshin.tenchisecurity.com/#operation/listAllAlertComments>
        :param alert_id: the ID of the alert
        :return:
        """
        return self._paginate(
            self._get_alert_comment_page,
            size=size,
            alert_id=alert_id,
        )

    def update_alert(
        self,
        organization_id: Union[UUID, str],
        scan_target_id: Union[UUID, str],
        alert_id: Union[UUID, str],
        state: Optional[AlertState],
        labels: Optional[Iterable[str]],
        comment: Optional[str],
    ) -> Dict:
        """
        Update alert.
        <https://api.zanshin.tenchisecurity.com/#operation/editOrganizationScanTargetAlertById>
        :param comment:
        :param labels:
        :param state:
        :param scan_target_id:
        :param organization_id:
        :param alert_id: the ID of the alert
        :return: the decoded JSON object returned by the API
        """

        body = dict()
        if state:
            body["state"] = state

        if labels:
            body["labels"] = labels

        if comment:
            body["comment"] = comment

        return self._request(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}/alerts/{validate_uuid(alert_id)}",
            body=body,
        ).json()

    def batch_update_alerts_state(
        self,
        organization_id: Union[UUID, str],
        state: AlertState,
        dry_run: bool,
        comment: str,
        scan_target_ids: Optional[Iterable[Union[UUID, str]]] = None,
        alert_ids: Optional[Iterable[str]] = None,
        states: Optional[Iterable[AlertState]] = None,
        rules: Optional[Iterable[str]] = None,
        severities: Optional[Iterable[str]] = None,
        include_empty_scan_target_tags: Optional[bool] = None,
    ) -> Dict:
        body = {
            "state": validate_class(state, AlertState).value,
            "comment": validate_class(comment, str),
            "condition": {
                "dryRun": validate_class(dry_run, bool),
                "scanTargetIds": (
                    [
                        validate_uuid(scan_target_id)
                        for scan_target_id in scan_target_ids
                    ]
                    if scan_target_ids
                    else None
                ),
                "states": (
                    [validate_class(state, AlertState).value for state in states]
                    if states
                    else None
                ),
                "severities": (
                    [validate_class(severity, AlertSeverity) for severity in severities]
                    if severities
                    else None
                ),
                "selection": {
                    "rules": (
                        [validate_class(rule, str) for rule in rules] if rules else None
                    ),
                    "alertIds": (
                        [validate_uuid(alert_id) for alert_id in alert_ids]
                        if alert_ids
                        else None
                    ),
                },
                "includeEmptyScanTargetTags": (
                    validate_class(include_empty_scan_target_tags, bool)
                    if include_empty_scan_target_tags is not None
                    else None
                ),
            },
        }

        responses = []
        endpoint = (
            f"/organizations/{validate_uuid(organization_id)}/alerts/status/batch"
        )

        # Make initial request
        response = self._request("PUT", endpoint, body=body)
        response_data = response.json()
        responses.append(response_data)
        remaining_alerts_count = response_data.get("remaining", 0)

        if dry_run:
            return response.json()

        # IF NOT DRY RUN, Continue making requests while there are remaining alerts to process
        while remaining_alerts_count > 0:
            response = self._request("PUT", endpoint, body=body)
            response_data = response.json()

            responses.append(response_data)
            remaining_alerts_count = response_data.get("remaining", 0)

        # Merge all responses into one to keep the same response format
        merged_response = {
            "count": sum(r.get("count", 0) for r in responses),
            "dry_run": dry_run,
            "remaining": 0,
        }

        return merged_response

    def create_alert_comment(
        self,
        organization_id: Union[UUID, str],
        scan_target_id: Union[UUID, str],
        alert_id: Union[UUID, str],
        comment: str,
    ) -> Iterator[Dict]:
        """
        Iterates over the comment of an alert.
        <https://api.zanshin.tenchisecurity.com/#operation/listAllAlertComments>
        :param comment:
        :param organization_id: the ID of the organization
        :param scan_target_id: the ID of the scan target
        :param alert_id: the ID of the alert
        :return:
        """

        body = {"comment": comment}

        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}/alerts/{validate_uuid(alert_id)}/comments",
            body=body,
        ).json()

    def get_organization_alert(
        self, organization_id: Union[UUID, str], alert_id: Union[UUID, str]
    ) -> Dict:
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/alerts/{validate_uuid(alert_id)}",
        ).json()

    def create_organization_alert_comment(
        self,
        organization_id: Union[UUID, str],
        alert_id: Union[UUID, str],
        comment: str,
    ) -> Dict:
        body = {"comment": validate_class(comment, str)}
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/alerts/{validate_uuid(alert_id)}/comments",
            body=body,
        ).json()

    def _get_grouped_follower_alerts_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
        body: Optional[Dict] = None,
    ) -> Dict:
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followers/alerts/rules",
            params=self._page_params(cursor=cursor, size=size),
            body=self._body_or_empty(body),
        ).json()

    def iter_grouped_follower_alerts(
        self,
        organization_id: Union[UUID, str],
        body: Optional[Dict] = None,
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_grouped_follower_alerts_page,
            organization_id=organization_id,
            body=body,
            size=size,
        )
