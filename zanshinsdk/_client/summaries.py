from __future__ import annotations

from typing import Dict, Iterable, Optional, Union
from uuid import UUID

from zanshinsdk.common.enums import AlertSeverity, ScanTargetKind
from zanshinsdk.common.validators import validate_class, validate_uuid


class _SummaryEndpoints:
    ###################################################
    # Summary
    ###################################################

    def get_alert_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/summaries/alerts",
            body=self._body_or_empty(body),
        )

    def get_compliance_detail_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/summaries/compliances/details",
            body=self._body_or_empty(body),
        )

    def get_compliance_overtime_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/summaries/compliances/overtime",
            body=self._body_or_empty(body),
        )

    def get_scan_target_overtime_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/summaries/scantargets/overtime",
            body=self._body_or_empty(body),
        )

    def get_score_detail_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/summaries/scores/details",
            body=self._body_or_empty(body),
        )

    def get_score_overtime_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/summaries/scores/overtime",
            body=self._body_or_empty(body),
        )

    def get_following_compliance_detail_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followings/summaries/compliances/details",
            body=self._body_or_empty(body),
        )

    def get_following_compliance_overtime_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followings/summaries/compliances/overtime",
            body=self._body_or_empty(body),
        )

    def get_following_scan_target_overtime_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followings/summaries/scantargets/overtime",
            body=self._body_or_empty(body),
        )

    def get_following_score_detail_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followings/summaries/scores/details",
            body=self._body_or_empty(body),
        )

    def get_following_score_overtime_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followings/summaries/scores/overtime",
            body=self._body_or_empty(body),
        )

    def get_follower_scan_target_detail_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followers/summaries/scantargets/details",
            body=self._body_or_empty(body),
        )

    def get_follower_scan_target_overtime_summary(
        self, organization_id: Union[UUID, str], body: Optional[Dict] = None
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followers/summaries/scantargets/overtime",
            body=self._body_or_empty(body),
        )

    def get_global_alert_score_summary(self, body: Optional[Dict] = None) -> Dict:
        return self._request_json(
            "POST", "/summaries/alerts/scores", body=self._body_or_empty(body)
        )

    def get_scan_targets_following_summary(
        self,
        organization_id: Union[UUID, str],
        following_ids: Optional[Iterable[Union[UUID, str]]] = None,
        following_tags: Optional[Iterable[str]] = None,
        scan_target_kinds: Optional[Iterable[Union[ScanTargetKind, str]]] = None,
        alert_severities: Optional[Iterable[Union[AlertSeverity, str]]] = None,
        include_empty_following_tags: Optional[bool] = None,
    ) -> Dict:
        """
        Get scan target following summary.
        <https://api.zanshin.tenchisecurity.com/#tag/Summaries/operation/summaries_getScanTargetFollowingSummaryHandler>
        :param organization_id: the ID of the organization
        :param following_ids: optional list of IDs of organizations being followed
        :param following_tags: optional list of tags of followed scan targets
        :param scan_target_kinds: optional list of scan targets kinds (AWS, GCP, AZURE)
        :param alert_severities: optional list of severities
        :return: JSON object containing the following summaries
        """
        body = {}

        if following_ids:
            validate_class(following_ids, Iterable)
            body["followingIds"] = [
                validate_uuid(following_id) for following_id in following_ids
            ]

        if following_tags:
            validate_class(following_tags, Iterable)
            body["followingTags"] = [
                validate_class(following_tag, str) for following_tag in following_tags
            ]

        if scan_target_kinds:
            validate_class(scan_target_kinds, Iterable)
            body["scanTargetKinds"] = [
                validate_class(scan_target_kind, ScanTargetKind)
                for scan_target_kind in scan_target_kinds
            ]

        if alert_severities:
            validate_class(alert_severities, Iterable)
            body["alertSeverities"] = [
                validate_class(alert_severity, AlertSeverity)
                for alert_severity in alert_severities
            ]

        if include_empty_following_tags is not None:
            validate_class(include_empty_following_tags, bool)
            body["includeEmptyFollowingTags"] = include_empty_following_tags

        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}"
            "/followings/summaries/scantargets/details",
            body=body,
        ).json()

    def get_scan_target_detail_summary(
        self,
        organization_id: Union[UUID, str],
        scan_target_ids: Optional[Iterable[Union[UUID, str]]] = None,
        scan_target_tags: Optional[Iterable[str]] = None,
        scan_target_kinds: Optional[Iterable[Union[ScanTargetKind, str]]] = None,
        alert_severities: Optional[Iterable[Union[AlertSeverity, str]]] = None,
    ) -> Dict:
        """
        Get scan target following summary.
        <https://api.zanshin.tenchisecurity.com/#tag/Summaries/operation/summaries_getScanTargetDetailSummaryHandler>
        :param organization_id: the ID of the organization
        :param scan_target_ids: optional list of scan target IDs
        :param scan_target_tags: optional list of tags of organization scan targets
        :param scan_target_kinds: optional list of scan targets kinds (AWS, GCP, AZURE)
        :param alert_severities: optional list of severities
        :return: JSON object containing the following summaries
        """
        body = {}

        if scan_target_ids:
            validate_class(scan_target_ids, Iterable)
            body["scanTargetIds"] = [
                validate_uuid(scan_target_id) for scan_target_id in scan_target_ids
            ]

        if scan_target_tags:
            validate_class(scan_target_tags, Iterable)
            body["scanTargetTags"] = [
                validate_class(scan_target_tag, str)
                for scan_target_tag in scan_target_tags
            ]

        if scan_target_kinds:
            validate_class(scan_target_kinds, Iterable)
            body["scanTargetKinds"] = [
                validate_class(scan_target_kind, ScanTargetKind)
                for scan_target_kind in scan_target_kinds
            ]

        if alert_severities:
            validate_class(alert_severities, Iterable)
            body["alertSeverities"] = [
                validate_class(alert_severity, AlertSeverity)
                for alert_severity in alert_severities
            ]

        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/summaries"
            "/scantargets/details",
            body=body,
        ).json()
