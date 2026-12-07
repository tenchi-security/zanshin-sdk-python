from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any, Dict, Iterable, Iterator, Optional, Union
from uuid import UUID

from pydantic import BaseModel, Field

from zanshinsdk.common.enums import (
    AlertSeverity,
    Day,
    Frequency,
    ScanTargetGroupKind,
    ScanTargetKind,
    TimeOfDay,
)
from zanshinsdk.common.targets import ScanTargetGroupCredentialListORACLE
from zanshinsdk.common.validators import validate_class, validate_int, validate_uuid


class ScanTargetSchedule(BaseModel):
    frequency: Frequency
    time_of_day: Optional[TimeOfDay] = Field(TimeOfDay.NIGHT, alias="timeOfDay")
    day: Optional[Day] = Day.SUNDAY

    def value(self):
        if self.frequency in (Frequency.SIX_HOURS, Frequency.TWELVE_HOURS):
            return {"frequency": self.frequency.value}
        if self.frequency == Frequency.WEEKLY:
            return {
                "frequency": self.frequency.value,
                "timeOfDay": self.time_of_day.value,
                "day": self.day.value,
            }
        return {
            "frequency": self.frequency.value,
            "timeOfDay": self.time_of_day.value,
        }

    def json(self):
        return json.dumps(self.value())


DAILY = ScanTargetSchedule(frequency=Frequency.DAILY, time_of_day=TimeOfDay.NIGHT)
WEEKLY = ScanTargetSchedule(
    frequency=Frequency.WEEKLY, time_of_day=TimeOfDay.NIGHT, day=Day.SUNDAY
)


class _ScanTargetEndpoints:
    @staticmethod
    def _scan_target_kind(kind: Union[ScanTargetKind, ScanTargetGroupKind, str]) -> str:
        if not isinstance(kind, str):
            raise TypeError("Scan target kind must be a string or kind enum")
        if re.fullmatch(r"[A-Z][A-Z0-9_]*", kind) is None:
            raise ValueError("Scan target kind must be an uppercase identifier")
        if isinstance(kind, (ScanTargetKind, ScanTargetGroupKind)):
            return kind.value
        return kind

    @staticmethod
    def _credential_mapping(credential: Mapping[str, Any]) -> Dict:
        if not isinstance(credential, Mapping):
            raise TypeError("Credential must be a mapping")
        if any(not isinstance(key, str) for key in credential):
            raise TypeError("Credential keys must be strings")
        return dict(credential)

    @staticmethod
    def _scan_target_schedule(schedule: Union[ScanTargetSchedule, Dict]) -> Dict:
        if isinstance(schedule, ScanTargetSchedule):
            return schedule.value()
        return validate_class(schedule, dict)

    ###################################################
    # Organization Scan Target
    ###################################################

    def _get_organization_scan_targets_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        """
        Internal method to get a page of the scan targets of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationScanTargets>
        :param organization_id: the ID of the organization
        :param cursor: the cursor for pagination
        :param size: the number of items per page
        :return: a dict representing the page of scan targets
        """
        validate_int(size, min_value=1, required=True)
        params = {"size": size}
        if cursor:
            validate_class(cursor, str)
            params["cursor"] = cursor
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargets",
            params=params,
        ).json()

    def iter_organization_scan_targets(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        """
        Iterates over the scan targets of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationScanTargets>
        :param organization_id: the ID of the organization
        :param size: the number of items per page
        : return: an iterator over the scan target objects
        """
        return self._paginate(
            self._get_organization_scan_targets_page,
            size=size,
            organization_id=organization_id,
        )

    def create_organization_scan_target(
        self,
        organization_id: Union[UUID, str],
        kind: Union[ScanTargetKind, str],
        name: str,
        credential: Optional[Mapping[str, Any]] = None,
        schedule: Optional[Union[ScanTargetSchedule, Dict]] = DAILY,
        *,
        share: Optional[Dict] = None,
        tags: Optional[Iterable[str]] = None,
        notification: Optional[Iterable[Union[AlertSeverity, str]]] = None,
        options: Optional[Dict] = None,
        group_id: Optional[Union[UUID, str]] = None,
    ) -> Dict:
        """
        Create a new scan target in organization.
        <https://api.zanshin.tenchisecurity.com/#operation/scantarget_createScanTarget>
        :param organization_id: the ID of the organization
        :param kind: the kind of scan target
        :param name: the name of the scan target
        :param credential: kind-specific credentials, when required
        :param schedule: scan frequency; pass None to use the API default
        :param share: sharing configuration; defaults to no sharing
        :param tags: identification tags; defaults to an empty list
        :param notification: severities that trigger notifications
        :param options: configuration specific to the scan target kind
        :param group_id: scan target group this target belongs to
        :return: a dict representing the newly created scan target
        """
        kind = self._scan_target_kind(kind)
        validate_class(name, str)
        body = {
            "name": name,
            "kind": kind,
            "share": {"mode": "NONE"} if share is None else validate_class(share, dict),
            "tags": [] if tags is None else [validate_class(tag, str) for tag in tags],
        }
        if credential is not None:
            body["credential"] = self._credential_mapping(credential)
        if schedule is not None:
            body["schedule"] = self._scan_target_schedule(schedule)
        if notification is not None:
            body["notification"] = [
                validate_class(severity, str) for severity in notification
            ]
        if options is not None:
            body["options"] = validate_class(options, dict)
        if group_id is not None:
            body["groupId"] = validate_uuid(group_id)

        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargets",
            body=body,
        ).json()

    def get_organization_scan_target(
        self, organization_id: Union[UUID, str], scan_target_id: Union[UUID, str]
    ) -> Dict:
        """
        Get scan target of organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationScanTargetById>
        :param scan_target_id:
        :param organization_id: the ID of the organization
        :return: a dict representing the scan target
        """
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}",
        ).json()

    def update_organization_scan_target(
        self,
        organization_id: Union[UUID, str],
        scan_target_id: Union[UUID, str],
        name: Optional[str] = None,
        schedule: Optional[Union[ScanTargetSchedule, Dict]] = None,
        *,
        options: Optional[Dict] = None,
        group_id: Optional[Union[UUID, str]] = None,
        account: Optional[str] = None,
        credential: Optional[Mapping[str, Any]] = None,
        status: Optional[str] = None,
        notification: Optional[Iterable[Union[AlertSeverity, str]]] = None,
        share: Optional[Dict] = None,
        tags: Optional[Iterable[str]] = None,
        status_reason: Optional[str] = None,
    ) -> Dict:
        """
        Update scan target of organization.
        <https://api.zanshin.tenchisecurity.com/#operation/scantarget_updateScanTarget>
        :param schedule: scan frequency
        :param scan_target_id: the ID of the scan target
        :param name: the scan target display name
        :param organization_id: the ID of the organization
        :return: a dict representing the scan target
        """

        body = {}
        if name is not None:
            body["name"] = validate_class(name, str)
        if schedule is not None:
            body["schedule"] = self._scan_target_schedule(schedule)
        if options is not None:
            body["options"] = validate_class(options, dict)
        if group_id is not None:
            body["groupId"] = validate_uuid(group_id)
        if account is not None:
            body["account"] = validate_class(account, str)
        if credential is not None:
            body["credential"] = self._credential_mapping(credential)
        if status is not None:
            body["status"] = validate_class(status, str)
        if notification is not None:
            body["notification"] = [
                validate_class(severity, str) for severity in notification
            ]
        if share is not None:
            body["share"] = validate_class(share, dict)
        if tags is not None:
            body["tags"] = [validate_class(tag, str) for tag in tags]
        if status_reason is not None:
            body["statusReason"] = validate_class(status_reason, str)

        return self._request(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}",
            body=body,
        ).json()

    def delete_organization_scan_target(
        self, organization_id: Union[UUID, str], scan_target_id: Union[UUID, str]
    ) -> bool:
        """
        Delete scan target of organization.
        <https://api.zanshin.tenchisecurity.com/#operation/deleteOrganizationScanTargetById>
        :param organization_id: the ID of the organization
        :param scan_target_id:
        :return: a boolean if success
        """
        return self._request(
            "DELETE",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}",
        ).json()

    def iter_organization_scan_target_tags(
        self, organization_id: Union[UUID, str]
    ) -> Iterator[str]:
        yield from self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/tags",
        ).json()

    def start_organization_scan_target_scan(
        self,
        organization_id: Union[UUID, str],
        scan_target_id: Union[UUID, str],
        force: Optional[bool],
    ) -> bool:
        """
        Starts a scan on the specified scan target.
        <https://api.zanshin.tenchisecurity.com/#operation/scanOrganizationScanTarget>
        :param organization_id: the ID of organization the scan target belongs to
        :param scan_target_id: the ID of the scan target
        :param force: whether to force a scan that is in state NEW or INVALID_CREDENTIAL
        :return: a boolean if success
        """

        params = {
            "force": "true" if force else "false"  # Http params are always strings
        }
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}/scan",
            params=params,
        ).json()

    def stop_organization_scan_target_scan(
        self, organization_id: Union[UUID, str], scan_target_id: Union[UUID, str]
    ) -> bool:
        """
        Stop a scan on the specific scan target
        :param organization_id: the ID of organization the scan target belongs to
        :param scan_target_id: the ID of the scan target
        :return: a boolean if success
        """
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}/stop",
        ).json()

    def check_organization_scan_target(
        self, organization_id: Union[UUID, str], scan_target_id: Union[UUID, str]
    ) -> Dict:
        """
        Check scan target.
        <https://api.zanshin.tenchisecurity.com/#operation/checkOrganizationScanTarget>
        :param organization_id: the ID of organization the scan target belongs to
        :param scan_target_id: the ID of the scan target
        :return: a dict representing the scan target
        """
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}/check",
        ).json()

    def request_organization_scan_target_deletion(
        self,
        organization_id: Union[UUID, str],
        scan_target_id: Union[UUID, str],
        body: Dict,
    ) -> bool:
        """Request review of a scan target deletion."""
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}/request/delete",
            body=self._body_or_empty(body, required=True),
        ).json()

    def create_scan_target_suggestion(
        self,
        organization_id: Union[UUID, str],
        following_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        """Suggest a scan target to a followed organization."""
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followings/"
            f"{validate_uuid(following_id)}/scantargets/suggestions",
            body=self._body_or_empty(body, required=True),
        )

    def _get_scan_target_suggestions_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/suggestions",
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_scan_target_suggestions(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        """Iterate over scan target suggestions for an organization."""
        return self._paginate(
            self._get_scan_target_suggestions_page,
            organization_id=organization_id,
            size=size,
        )

    def get_scan_target_suggestion(
        self, organization_id: Union[UUID, str], suggestion_id: Union[UUID, str]
    ) -> Dict:
        """Get a scan target suggestion."""
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/suggestions/{validate_uuid(suggestion_id)}",
        )

    def decline_scan_target_suggestion(
        self, organization_id: Union[UUID, str], suggestion_id: Union[UUID, str]
    ) -> bool:
        """Decline a scan target suggestion."""
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/suggestions/{validate_uuid(suggestion_id)}/decline",
        ).json()

    ###################################################
    # Scan Target OAuth
    ###################################################

    def generate_organization_scan_target_certificate(
        self, organization_id: Union[UUID, str], scan_target_id: Union[UUID, str]
    ) -> Dict:
        """Issue an MS365 certificate; Zanshin retains its private key.

        Returns ``downloadLink`` for the public certificate. This mutates the
        scanner credential and must not be retried blindly after interruption.
        """
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}/genCertificate",
        )

    def get_scan_target_oauth_link(
        self,
        organization_id: Union[UUID, str],
        scan_target_id: Union[UUID, str],
    ) -> Dict:
        """
        Retrieve a link to authorize zanshin to read info from their target.

        Mandatory for scan targets of kind:
            * ZENDESK
            * GWORKSPACE
            * SLACK
            * BITBUCKET
            * JIRA
            * GITLAB
            * SALESFORCE
        :return: a dict with the link
        """
        path = (
            f"/oauth/link"
            f"?organizationId={validate_uuid(organization_id)}"
            f"&scanTargetId={validate_uuid(scan_target_id)}"
        )

        return self._request("GET", path).json()

    def get_scan_target_group_oauth_link(
        self,
        organization_id: Union[UUID, str],
        scan_target_group_id: Union[UUID, str],
    ):
        """
        Retrieve a link to authorize zanshin to read info from their target group.

        Mandatory for scan target groups of kind:
            * BITBUCKET
            * GITLAB
        :return: a dict with the link
        """
        path = (
            f"/oauth/link"
            f"?organizationId={validate_uuid(organization_id)}"
            f"&scanTargetGroupId={validate_uuid(scan_target_group_id)}"
        )

        return self._request("GET", path).json()

    def get_gworkspace_oauth_link(
        self, organization_id: Union[UUID, str], scan_target_id: Union[UUID, str]
    ) -> Dict:
        """
        Retrieve a link to allow the user to authorize zanshin to read info from their gworkspace environment.
        <https://api.zanshin.tenchisecurity.com/#operation/getGworkspaceOauthLink>
        :return: a dict with the link
        """
        return self._request(
            "GET",
            f"/gworkspace/oauth/link?scanTargetId={validate_uuid(scan_target_id)}"
            f"&organizationId={validate_uuid(organization_id)}",
        ).json()

    ###################################################
    # Organization Scan Target Scan
    ###################################################

    def _get_organization_scan_target_scans_page(
        self,
        organization_id: Union[UUID, str],
        scan_target_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}/scans",
            params=self._page_params(cursor=cursor, size=size),
        ).json()

    def iter_organization_scan_target_scans(
        self,
        organization_id: Union[UUID, str],
        scan_target_id: Union[UUID, str],
        size: int = 1000,
    ) -> Iterator[Dict]:
        """Iterate over all pages of a scan target's scan history."""
        return self._paginate(
            self._get_organization_scan_target_scans_page,
            organization_id=organization_id,
            scan_target_id=scan_target_id,
            size=size,
        )

    def get_organization_scan_target_scan(
        self,
        organization_id: Union[UUID, str],
        scan_target_id: Union[UUID, str],
        scan_id: Union[UUID, str],
    ) -> Dict:
        """
        Get scan of scan target.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationScanTargetScanSlot>
        :param organization_id: the ID of the organization
        :param scan_target_id: the ID of the scan target
        :param scan_id: the ID of the scan
        :return: a dict representing the scan
        """
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargets/"
            f"{validate_uuid(scan_target_id)}/scans/{scan_id}",
        ).json()

    ###################################################
    # Organization Scan Target Groups
    ###################################################

    def _get_organization_scan_target_groups_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        """
        Internal method to get a page of the scan target groups of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationScanTargetGroups>
        :param organization_id: the ID of the organization
        :param cursor: the cursor for pagination
        :param size: the number of items per page
        :return: a dict representing the page of scan target groups
        """
        validate_int(size, min_value=1, required=True)
        params = {"size": size}
        if cursor:
            validate_class(cursor, str)
            params["cursor"] = cursor
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups",
            params=params,
        ).json()

    def iter_organization_scan_target_groups(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        """
        Iterates over the scan targets groups.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationScanTargetGroups>
        :param organization_id: the ID of the organization
        :param size: the number of items per page
        : return: an iterator over the scan target groups
        """
        return self._paginate(
            self._get_organization_scan_target_groups_page,
            size=size,
            organization_id=organization_id,
        )

    def get_organization_scan_target_group(
        self, organization_id: Union[UUID, str], scan_target_group_id: Union[UUID, str]
    ) -> Dict:
        """
        Get scan target group of organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationScanTargetGroupById>
        :param scan_target_group_id:
        :param organization_id: the ID of the organization
        :return: a dict representing the scan target group
        """
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups/"
            f"{validate_uuid(scan_target_group_id)}",
        ).json()

    def create_scan_target_group(
        self,
        organization_id: Union[UUID, str],
        kind: Union[ScanTargetKind, ScanTargetGroupKind, str],
        name: str,
        *,
        credential: Optional[Mapping[str, Any]] = None,
        schedule: Optional[Union[ScanTargetSchedule, Dict]] = None,
        notification: Optional[Iterable[Union[AlertSeverity, str]]] = None,
    ) -> Dict:
        """
        Create a new scan target group.
        <https://api.zanshin.tenchisecurity.com/#operation/createOrganizationScanTargetGroup>
        :param organization_id: the ID of the organization
        :param kind: The type of cloud of this scan target group
        :param name: the name of the scan target group
        :return: a dict representing the newly created scan target group
        """
        if isinstance(kind, ScanTargetKind):
            kind = ScanTargetGroupKind(kind.value)
        kind = self._scan_target_kind(kind)
        validate_class(name, str)
        body = {
            "name": name,
            "kind": kind,
        }
        if credential is not None:
            body["credential"] = self._credential_mapping(credential)
        if schedule is not None:
            body["schedule"] = self._scan_target_schedule(schedule)
        if notification is not None:
            body["notification"] = [
                validate_class(severity, str) for severity in notification
            ]

        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups",
            body=body,
        ).json()

    def update_scan_target_group(
        self,
        organization_id: Union[UUID, str],
        scan_target_group_id: Union[UUID, str],
        name: str,
        *,
        schedule: Optional[Union[ScanTargetSchedule, Dict]] = None,
        notification: Optional[Iterable[Union[AlertSeverity, str]]] = None,
    ) -> Dict:
        """
        Update scan target group.
        <https://api.zanshin.tenchisecurity.com/#operation/UpdateOrganizationScanTargetGroup>
        :param scan_target_group_id: the ID of the scan target group
        :param name: The scan target group assigned name
        :param organization_id: the ID of the organization
        :return: a dict representing the scan target group
        """

        body = {"name": validate_class(name, str)}
        if schedule is not None:
            body["schedule"] = self._scan_target_schedule(schedule)
        if notification is not None:
            body["notification"] = [
                validate_class(severity, str) for severity in notification
            ]

        return self._request(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups/"
            f"{validate_uuid(scan_target_group_id)}",
            body=body,
        ).json()

    def iter_scan_target_group_compartments(
        self, organization_id: Union[UUID, str], scan_target_group_id: Union[UUID, str]
    ) -> Iterator[Dict]:
        """
        Iterates over the compartments of a scan target group.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationComapartmentsFromScanTargetGroup>
        :param organization_id: the ID of the organization
        :param scan_target_group_id: the ID of the scan target group
        :return: an iterator over the compartments of a scan target group
        """
        yield from self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups/"
            f"{validate_uuid(scan_target_group_id)}/targets",
        ).json()

    def iter_scan_target_group_targets(
        self, organization_id: Union[UUID, str], scan_target_group_id: Union[UUID, str]
    ) -> Iterator[Dict]:
        """Iterate over the resources available in a scan target group."""
        return self.iter_scan_target_group_compartments(
            organization_id, scan_target_group_id
        )

    def get_scan_target_group_script(
        self, organization_id: Union[UUID, str], scan_target_group_id: Union[UUID, str]
    ) -> Dict:
        """
        Get the terraform download URL of the scan target group.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationScanTargetGroupScrip>
        :param organization_id: the ID of the organization
        :param scan_target_group_id: the ID of the scan target group
        :return: Scan target group terraform URL
        """
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups/"
            f"{validate_uuid(scan_target_group_id)}/scripts",
        ).json()

    def iter_scan_targets_from_group(
        self, organization_id: Union[UUID, str], scan_target_group_id: Union[UUID, str]
    ) -> Iterator[Dict]:
        """
        Iterates over the scan targets of a group.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationScanTargetFromScanTargetGroup>
        :param organization_id: the ID of the organization
        :param scan_target_group_id: the ID of the scan target group
        :return: an iterator over scan targets of a group
        """
        yield from self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups/"
            f"{validate_uuid(scan_target_group_id)}/scantargets",
        ).json()

    def delete_organization_scan_target_group(
        self,
        organization_id: Union[UUID, str],
        scan_target_group_id: Union[UUID, str],
        delete_scan_targets: Optional[bool] = None,
    ) -> bool:
        """
        Delete scan target group of organization.
        <https://api.zanshin.tenchisecurity.com/#operation/deleteOrganizationScanTargetGroupById>
        :param organization_id: the ID of the organization
        :param scan_target_group_id:
        :return: a boolean if success
        """
        request_options = {}
        if delete_scan_targets is not None:
            request_options["params"] = {
                "deleteScanTargets": validate_class(delete_scan_targets, bool)
            }
        return self._request(
            "DELETE",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups/"
            f"{validate_uuid(scan_target_group_id)}",
            **request_options,
        ).json()

    def insert_scan_target_group_credential(
        self,
        organization_id: Union[UUID, str],
        scan_target_group_id: Union[UUID, str],
        credential: Union[ScanTargetGroupCredentialListORACLE, Mapping[str, Any]],
    ) -> None:
        """
        Insert an already created scan target group.
        <https://api.zanshin.tenchisecurity.com/#operation/UpdateOrganizationScanTargetGroupCredential>
        :param organization_id: the ID of the organization
        :param scan_target_group_id: the ID of the scan target group
        :param credential: scan target group credential for Oracle Cloud Infrastructure (OCI)
        :return: None after successful signing
        """

        return self.sign_scan_target_group(
            organization_id, scan_target_group_id, credential
        )

    def update_scan_target_group_credential(
        self,
        organization_id: Union[UUID, str],
        scan_target_group_id: Union[UUID, str],
        credential: Mapping[str, Any],
    ) -> None:
        self._request(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups/"
            f"{validate_uuid(scan_target_group_id)}/credential",
            body={"credential": self._credential_mapping(credential)},
        )

    def sign_scan_target_group(
        self,
        organization_id: Union[UUID, str],
        scan_target_group_id: Union[UUID, str],
        credential: Mapping[str, Any],
    ) -> None:
        self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups/"
            f"{validate_uuid(scan_target_group_id)}",
            body={"credential": self._credential_mapping(credential)},
        )

    def create_scan_targets_from_group(
        self,
        organization_id: Union[UUID, str],
        scan_target_group_id: Union[UUID, str],
        scan_targets: Iterable[Dict],
    ) -> list[Dict]:
        """Create scan targets using the selected resources in a group."""
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/scantargetgroups/"
            f"{validate_uuid(scan_target_group_id)}/targets",
            body={"scanTargets": [validate_class(item, dict) for item in scan_targets]},
        ).json()

    def create_scan_target_by_compartments(
        self,
        organization_id: Union[UUID, str],
        scan_target_group_id: Union[UUID, str],
        name: str,
        ocid: str,
        *,
        share: Optional[Dict] = None,
        tags: Optional[Iterable[str]] = None,
    ) -> list[Dict]:
        """
        Create Scan Targets from previous listed compartments inside the scan target group.
        <https://api.zanshin.tenchisecurity.com/#operation/scantargetgroup_createScanTargetsByGroup>
        :param organization_id: the ID of the organization
        :param scan_target_group_id: the ID of the scan target group
        :param ocid: Oracle Cloud Infrastructure (OCI) Compartment Id
        :param name: the name of the scan target group
        :return: a list of created scan targets
        """
        validate_class(ocid, str)
        validate_class(name, str)

        scan_target = {
            "name": name,
            "ocid": ocid,
            "share": {"mode": "NONE"} if share is None else validate_class(share, dict),
            "tags": [] if tags is None else [validate_class(tag, str) for tag in tags],
        }
        return self.create_scan_targets_from_group(
            organization_id, scan_target_group_id, [scan_target]
        )
