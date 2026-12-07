from __future__ import annotations

from json import JSONDecodeError
from typing import Dict, Iterable, Iterator, Optional, Union
from uuid import UUID

from zanshinsdk.common.enums import Role
from zanshinsdk.common.validators import (
    validate_class,
    validate_date,
    validate_int,
    validate_uuid,
)


class _OrganizationEndpoints:
    ###################################################
    # Organization
    ###################################################

    def _get_organizations_page(
        self, cursor: Optional[str] = None, size: int = 1000
    ) -> Dict:
        """
        Internal method to get a page of the organizations of current logged user.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizations>
        :param cursor: the cursor for pagination
        :param size: the number of items per page
        :return: a dict representing the page of organizations
        """
        validate_int(size, min_value=1, required=True)
        params = {"size": size}
        if cursor:
            validate_class(cursor, str)
            params["cursor"] = cursor
        return self._request("GET", "/organizations", params=params).json()

    def iter_organizations(self, size: int = 1000) -> Iterator[Dict]:
        """
        Iterates over organizations of current logged user.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizations>
        :param size: the number of items per page
        :return: an iterator over the organizations objects
        """
        return self._paginate(self._get_organizations_page, size=size)

    def get_organization(self, organization_id: Union[UUID, str]) -> Dict:
        """
        Gets an organization given its ID.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationById>
        :param organization_id: the ID of the organization
        :return: a dict representing the organization detail
        """
        return self._request(
            "GET", f"/organizations/{validate_uuid(organization_id)}"
        ).json()

    def delete_organization(self, organization_id: Union[UUID, str]) -> bool:
        """
        Deletes an organization given its ID.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationById>
        :param organization_id: the ID of the organization
        :return: a boolean if success
        """
        return self._request(
            "DELETE", f"/organizations/{validate_uuid(organization_id)}"
        ).json()

    def update_organization(
        self,
        organization_id: Union[UUID, str],
        name: Optional[str],
        picture: Optional[str],
        email: Optional[str],
    ) -> Dict:
        """
        Update organization given its ID.
        <https://api.zanshin.tenchisecurity.com/#operation/editOrganizationById>
        :param organization_id: the ID of the organization
        :param name: the Name of the organization
        :param picture: the picture URL of the organization, accepted formats: jpg, jpeg, png, svg
        :param email: the e-mail contact of the organization
        :return: a dict representing the organization object
        """
        body = {"name": name, "picture": picture, "email": email}
        return self._request(
            "PUT", f"/organizations/{validate_uuid(organization_id)}", body=body
        ).json()

    def create_organization(self, name: str) -> Dict:
        """
        Create organization.
        <https://api.zanshin.tenchisecurity.com/#operation/createOrganization>
        :param name: the Name of the organization
        :return: a dict representing the organization
        """
        body = {"name": name}
        return self._request("POST", "/organizations", body=body).json()

    def get_organization_profile(self, organization_id: Union[UUID, str]) -> Dict:
        return self._request(
            "GET", f"/organizations/{validate_uuid(organization_id)}/profile"
        ).json()

    def update_organization_profile(
        self, organization_id: Union[UUID, str], body: Dict
    ) -> Dict:
        return self._request(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/profile",
            body=self._body_or_empty(body, required=True),
        ).json()

    def update_organization_status(
        self, organization_id: Union[UUID, str], body: Dict
    ) -> Dict:
        """Update an organization's status."""
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/status",
            body=self._body_or_empty(body, required=True),
        )

    def update_organization_member_profile(
        self, organization_id: Union[UUID, str], body: Dict
    ) -> Dict:
        """Update the current member's profile in an organization."""
        return self._request_json(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/members/me/profile",
            body=self._body_or_empty(body, required=True),
        )

    def accept_organization_member_invite_request(
        self, organization_id: Union[UUID, str], user_id: Union[UUID, str], body: Dict
    ) -> Dict:
        """Accept a user's request to join an organization."""
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/invites/requests/{validate_uuid(user_id)}/accept",
            body=self._body_or_empty(body, required=True),
        )

    def decline_organization_member_invite_request(
        self, organization_id: Union[UUID, str], user_id: Union[UUID, str]
    ) -> bool:
        """Decline a user's request to join an organization."""
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/invites/requests/{validate_uuid(user_id)}/decline",
        ).json()

    def get_organization_notifications(self, organization_id: Union[UUID, str]) -> Dict:
        """Get the current member's notifications."""
        return self._request_json(
            "GET", f"/organizations/{validate_uuid(organization_id)}/notifications"
        )

    def view_organization_notification(
        self, organization_id: Union[UUID, str], notification_id: Union[UUID, str]
    ) -> Dict:
        """Mark an organization notification as viewed."""
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/notifications/{validate_uuid(notification_id)}",
        )

    def delete_organization_notification(
        self, organization_id: Union[UUID, str], notification_id: Union[UUID, str]
    ) -> Dict:
        """Delete an organization notification."""
        return self._request_json(
            "DELETE",
            f"/organizations/{validate_uuid(organization_id)}/notifications/{validate_uuid(notification_id)}",
        )

    ###################################################
    # Organization Member
    ###################################################

    def _get_organization_members_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        """
        Gets a page of organization members.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationMembers>
        :param organization_id: the ID of the organization
        :param cursor: the cursor for pagination
        :param size: the number of items per page
        :return: a dict representing the page of organization members
        """
        validate_int(size, min_value=1)
        params = {"size": size}
        if cursor:
            params["cursor"] = cursor
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/members",
            params=params,
        ).json()

    def iter_organization_members(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        """
        Iterates over the users which are members of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationMembers>
        :param organization_id: the ID of the organization
        :param size: the number of items per page
        :return: an iterator over the organization members objects
        """
        return self._paginate(
            self._get_organization_members_page,
            size=size,
            organization_id=organization_id,
        )

    def get_organization_member(
        self, organization_id: Union[UUID, str], member_id: Union[UUID, str]
    ) -> Dict:
        """
        Get details on a user's organization membership.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationMembers>
        :param organization_id: the ID of the organization
        :param member_id: the ID of the member
        :return: a dict representing the organization member
        """
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/members/"
            f"{validate_uuid(member_id)}",
        ).json()

    def update_organization_member(
        self,
        organization_id: Union[UUID, str],
        member_id: Union[UUID, str],
        roles: Optional[Iterable[Role]],
    ) -> Dict:
        """
        Update organization member.
        <https://api.zanshin.tenchisecurity.com/#operation/editOrganizationMembersById>
        :param organization_id: the ID of the organization
        :param member_id: the ID of the member
        :param roles: the Role of the member (ADMIN, None)
        :return: a dict representing the organization member
        """
        body = {
            "roles": roles,
        }
        return self._request(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/members/{validate_uuid(member_id)}",
            body=body,
        ).json()

    def delete_organization_member(
        self, organization_id: Union[UUID, str], member_id: Union[UUID, str]
    ) -> bool:
        """
        Delete organization member.
        <https://api.zanshin.tenchisecurity.com/#operation/removeOrganizationMemberById>
        :param organization_id: the ID of the organization
        :param member_id: the ID of the member
        :return: a boolean if success
        """
        return self._request(
            "DELETE",
            f"/organizations/{validate_uuid(organization_id)}/members/"
            f"{validate_uuid(member_id)}",
        ).json()

    def reset_organization_member_mfa(
        self, organization_id: Union[UUID, str], member_id: Union[UUID, str]
    ) -> bool:
        """
        Reset organization member MFA.
        <https://api.zanshin.tenchisecurity.com/#operation/resetOrganizationMemberMfaById>
        :param organization_id: the ID of the organization
        :param member_id: the ID of the member
        :return: a boolean if success
        """
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/members/"
            f"{validate_uuid(member_id)}/mfa/reset",
        ).json()

    def reset_delete_organization_password(
        self, organization_id: Union[UUID, str], member_id: Union[UUID, str]
    ) -> bool:
        """
        Reset organization member Password.
        <https://api.zanshin.tenchisecurity.com/#operation/resetOrganizationMemberPasswordById>
        :param organization_id: the ID of the organization
        :param member_id: the ID of the member
        :return: a boolean if success
        """
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/members/"
            f"{validate_uuid(member_id)}/password/reset",
        ).json()

    ###################################################
    # Organization Member Invite
    ###################################################

    def _get_organization_members_invites_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        """
        Gets a page of organization members invites.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationInvites>
        :param organization_id: the ID of the organization
        :param cursor: the cursor for pagination
        :param size: the number of items per page
        :return: a dict representing the page of organization members invites
        """
        validate_int(size, min_value=1, required=True)
        params = {"size": size}
        if cursor:
            params["cursor"] = cursor
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/invites",
            params=params,
        ).json()

    def iter_organization_members_invites(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        """
        Iterates over the members invites of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrgamizationInvites>
        :param organization_id: the ID of the organization
        :param size: the number of items per page
        :return: an iterator over the organization members invites objects
        """
        return self._paginate(
            self._get_organization_members_invites_page,
            size=size,
            organization_id=organization_id,
        )

    def create_organization_members_invite(
        self,
        organization_id: Union[UUID, str],
        email: str,
        roles: Optional[Iterable[Role]],
    ) -> Iterator[Dict]:
        """
        Create organization member invite.
        <https://api.zanshin.tenchisecurity.com/#operation/createOrgamizationInvite>
        :param organization_id: the ID of the organization
        :param email: the e-mail of the new member
        :param roles: the Role of the member (ADMIN, None)
        :return: a dict representing the organization member invite
        """
        body = {
            "email": email,
            "roles": roles,
        }
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/invites",
            body=body,
        ).json()

    def get_organization_member_invite(
        self, organization_id: Union[UUID, str], email: str
    ) -> Iterator[Dict]:
        """
        Get organization member invite.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationInviteByEmail>
        :param organization_id: the ID of the organization
        :param email: the e-mail of the invited member
        :return: a dict representing the organization member invite
        """
        return self._request(
            "GET", f"/organizations/{validate_uuid(organization_id)}/invites/{email}"
        ).json()

    def delete_organization_member_invite(
        self, organization_id: Union[UUID, str], email: str
    ) -> bool:
        """
        Delete organization member invite.
        <https://api.zanshin.tenchisecurity.com/#operation/deleteOrganizationInviteByEmail>
        :param organization_id: the ID of the organization
        :param email: the e-mail of the invited member
        :return: a boolean if success
        """
        return self._request(
            "DELETE", f"/organizations/{validate_uuid(organization_id)}/invites/{email}"
        ).json()

    def resend_organization_member_invite(
        self, organization_id: Union[UUID, str], email: str
    ) -> Dict:
        """
        Resend organization member invitation.
        <https://api.zanshin.tenchisecurity.com/#operation/resendOrganizationInviteByEmail>
        :param organization_id: the ID of the organization
        :param email: the e-mail of the invited member
        :return: a boolean if success
        """
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/invites/{email}/resend",
        ).json()

    ###################################################
    # Organization Follower
    ###################################################

    def _get_organization_follower_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        """
        Internal method to get a page of the follower of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationFollowers>
        :param organization_id: the ID of the organization
        :param cursor: the cursor for pagination
        :param size: the number of items per page
        :return: a dict representing the page of organization followers
        """
        validate_int(size, min_value=1, required=True)
        params = {"size": size}
        if cursor:
            validate_class(cursor, str)
            params["cursor"] = cursor
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/followers",
            params=params,
        ).json()

    def iter_organization_followers(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        """
        Iterates over the followers of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationFollowers>
        :param organization_id: the ID of the organization
        :param size: the number of items per page
        :return: an iterator over the organization followers objects
        """
        return self._paginate(
            self._get_organization_follower_page,
            size=size,
            organization_id=organization_id,
        )

    def stop_organization_follower(
        self, organization_id: Union[UUID, str], follower_id: Union[UUID, str]
    ) -> bool:
        """
        Stops one organization follower of another.
        <https://api.zanshin.tenchisecurity.com/#operation/removeOrganizationFollower>
        :param organization_id: the ID of the organization
        :param follower_id: the ID of the follower
        :return: a boolean if success
        """
        return self._request(
            "DELETE",
            f"/organizations/{validate_uuid(organization_id)}/followers/"
            f"{validate_uuid(follower_id)}",
        ).json()

    def get_organization_follower(
        self, organization_id: Union[UUID, str], follower_id: Union[UUID, str]
    ) -> Dict:
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/followers/"
            f"{validate_uuid(follower_id)}",
        ).json()

    def update_organization_follower(
        self,
        organization_id: Union[UUID, str],
        follower_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/followers/"
            f"{validate_uuid(follower_id)}",
            body=self._body_or_empty(body, required=True),
        ).json()

    def accept_organization_follower_request(
        self, organization_id: Union[UUID, str], follower_id: Union[UUID, str]
    ) -> Dict:
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followers/"
            f"{validate_uuid(follower_id)}/requests/accept",
        ).json()

    def decline_organization_follower_request(
        self, organization_id: Union[UUID, str], follower_id: Union[UUID, str]
    ) -> Dict:
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followers/"
            f"{validate_uuid(follower_id)}/requests/decline",
        ).json()

    ###################################################
    # Organization Follower Request
    ###################################################

    def _get_organization_follower_request_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        """
        Internal method to get a page of the follower requests of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationFollowRequests>
        :param organization_id: the ID of the organization
        :param cursor: the cursor for pagination
        :param size: the number of items per page
        :return: a dict representing the page of organization follower requests
        """
        validate_int(size, min_value=1, required=True)
        params = {"size": size}
        if cursor:
            validate_class(cursor, str)
            params["cursor"] = cursor
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/followers/requests",
            params=params,
        ).json()

    def iter_organization_follower_requests(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        """
        Iterates over the follower requests of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationFollowRequests>
        :param organization_id: the ID of the organization
        :param size: the number of items per page
        :return: an iterator over the organization follower requests objects
        """
        return self._paginate(
            self._get_organization_follower_request_page,
            size=size,
            organization_id=organization_id,
        )

    def create_organization_follower_request(
        self, organization_id: Union[UUID, str], token: Union[UUID, str]
    ) -> Dict:
        """
        Create organization follower request.
        <https://api.zanshin.tenchisecurity.com/#operation/createOrganizationFollowRequests>
        :param organization_id: the ID of the organization
        :param token: the token of the follower request
        :return: a dict representing the organization follower
        """
        body = {
            "token": validate_uuid(token),
        }
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/followers/requests",
            body=body,
        ).json()

    def get_organization_follower_request(
        self, organization_id: Union[UUID, str], token: Union[UUID, str]
    ) -> Dict:
        """
        Get organization follower request.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationFollowRequestsByToken>
        :param organization_id: the ID of the organization
        :param token: the token of the follower request
        :return: a dict representing the organization follower
        """
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/followers/requests/"
            f"{validate_uuid(token)}",
        ).json()

    def delete_organization_follower_request(
        self, organization_id: Union[UUID, str], follower_id: Union[UUID, str]
    ) -> bool:
        """
        Delete organization follower request.
        <https://api.zanshin.tenchisecurity.com/#operation/deleteOrganizationFollowRequestsbyToken>
        :param organization_id: the ID of the organization
        :param follower_id: the ID of the follower
        :return: a boolean if success
        """
        return self._request(
            "DELETE",
            f"/organizations/{validate_uuid(organization_id)}/followers/requests/"
            f"{validate_uuid(follower_id)}",
        ).json()

    ###################################################
    # Organization Following
    ###################################################

    def _get_organization_following_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        """
        Internal method to get a page of the following of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationFollowing>
        :param organization_id: the ID of the organization whose followed organizations we should list
        :param cursor: the index of the first result to return
        :param size: the maximum number of results to return
        :return: an iterator over the JSON decoded followed organizations in the requested page
        """
        validate_int(size, min_value=1)
        params = {"size": size}
        if cursor:
            params["cursor"] = cursor
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/following",
            params=params,
        ).json()

    def iter_organization_following(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        """
        Iterates over the following of an organization.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationFollowing>
        :param organization_id: the ID of the organization whose followed organizations we should list
        :param size: the number of items per page
        :return: an iterator over the JSON decoded followed organizations
        """
        return self._paginate(
            self._get_organization_following_page,
            size=size,
            organization_id=organization_id,
        )

    def stop_organization_following(
        self, organization_id: Union[UUID, str], following_id: Union[UUID, str]
    ) -> bool:
        """
        Stops one organization following of another.
        <https://api.zanshin.tenchisecurity.com/#operation/removeOrganizationFollowingById>
        :param organization_id: the follower organization ID
        :param following_id:  the followed organization ID
        :return: a boolean indicating whether the operation was successful
        """
        return self._request(
            "DELETE",
            f"/organizations/{validate_uuid(organization_id)}/following/"
            f"{validate_uuid(following_id)}",
        ).json()

    def get_organization_following(
        self, organization_id: Union[UUID, str], following_id: Union[UUID, str]
    ) -> Dict:
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/following/"
            f"{validate_uuid(following_id)}",
        ).json()

    def update_organization_following(
        self,
        organization_id: Union[UUID, str],
        following_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/following/"
            f"{validate_uuid(following_id)}",
            body=self._body_or_empty(body, required=True),
        ).json()

    def get_organization_following_request_token(
        self, organization_id: Union[UUID, str]
    ) -> Union[Dict, str]:
        """Return the raw UUID token, or a JSON response from older deployments."""
        response = self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/following/requests/token",
        )
        try:
            return response.json()
        except JSONDecodeError:
            try:
                return str(UUID(response.text.strip()))
            except ValueError:
                raise ValueError("Invalid following request token response") from None

    def create_organization_following_request(
        self, organization_id: Union[UUID, str], body: Dict
    ) -> Dict:
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/following/requests",
            body=self._body_or_empty(body, required=True),
        ).json()

    def iter_organization_following_tags(
        self, organization_id: Union[UUID, str]
    ) -> Iterator[Dict]:
        yield from self._request(
            "GET", f"/organizations/{validate_uuid(organization_id)}/following/tags"
        ).json()

    ###################################################
    # Organization Following Request
    ###################################################

    def iter_organization_following_requests(
        self, organization_id: Union[UUID, str]
    ) -> Iterator[Dict]:
        """
        Returns all requests received by an organization to follow another.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationFollowingRequests>
        :param organization_id: the ID of the organization that was invited to follow another
        :return: an iterator over the JSON decoded following requests
        """
        yield from self._request(
            "GET", f"/organizations/{validate_uuid(organization_id)}/following/requests"
        ).json()

    def get_organization_following_request(
        self, organization_id: Union[UUID, str], following_id: Union[UUID, str]
    ) -> Dict:
        """
        Returns a request received by an organization to follow another.
        <https://api.zanshin.tenchisecurity.com/#operation/getOrganizationFollowingRequestByToken>
        :param organization_id: the ID of the organization
        :param following_id: the ID of the following
        :return: a dict representing the following request
        """
        return self._request(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/following/requests/"
            f"{validate_uuid(following_id)}",
        ).json()

    def accept_organization_following_request(
        self, organization_id: Union[UUID, str], following_id: Union[UUID, str]
    ) -> Dict:
        """
        Accepts a request to follow another organization.
        <https://api.zanshin.tenchisecurity.com/#operation/acceptOrganizationFollowingRequestByToken>
        :param organization_id: the ID of the organization who was invited to follow another
        :param following_id: the ID of the organization who is going to be followed
        :return: a decoded JSON object describing the newly established following relationship
        """
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/following/requests/"
            f"{validate_uuid(following_id)}/accept",
        ).json()

    def decline_organization_following_request(
        self, organization_id: Union[UUID, str], following_id: Union[UUID, str]
    ) -> Dict:
        """
        Declines a request to follow another organization.
        <https://api.zanshin.tenchisecurity.com/#operation/declineOrganizationFollowingRequestByToken>
        :param organization_id: the ID of the organization who was invited to follow another
        :param following_id: the ID of the organization who was going to be followed
        :return: a decoded JSON object describing the newly established following relationship
        """
        return self._request(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/following/requests/"
            f"{validate_uuid(following_id)}/decline",
        ).json()

    ###################################################
    # Events
    ###################################################

    def get_event_names(self) -> Dict:
        return self._request_json("GET", "/events/names")

    def _get_organization_events_page(
        self,
        organization_id: Union[UUID, str],
        start: Optional[str] = None,
        end: Optional[str] = None,
        name: Optional[str] = None,
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        params = self._page_params(cursor=cursor, size=size)
        if start:
            params["start"] = validate_date(start).isoformat()
        if end:
            params["end"] = validate_date(end).isoformat()
        if name:
            params["name"] = validate_class(name, str)
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/events",
            params=params,
        )

    def iter_organization_events(
        self,
        organization_id: Union[UUID, str],
        start: Optional[str] = None,
        end: Optional[str] = None,
        name: Optional[str] = None,
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_organization_events_page,
            organization_id=organization_id,
            start=start,
            end=end,
            name=name,
            size=size,
        )

    ###################################################
    # Organization Contacts
    ###################################################

    def _get_organization_contacts_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/contacts",
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_organization_contacts(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_organization_contacts_page,
            organization_id=organization_id,
            size=size,
        )

    def create_organization_contact(
        self, organization_id: Union[UUID, str], body: Dict
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/contacts",
            body=self._body_or_empty(body, required=True),
        )

    def get_organization_contact(
        self, organization_id: Union[UUID, str], contact_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/contacts/{validate_uuid(contact_id)}",
        )

    def update_organization_contact(
        self,
        organization_id: Union[UUID, str],
        contact_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/contacts/{validate_uuid(contact_id)}",
            body=self._body_or_empty(body, required=True),
        )

    def delete_organization_contact(
        self, organization_id: Union[UUID, str], contact_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "DELETE",
            f"/organizations/{validate_uuid(organization_id)}/contacts/{validate_uuid(contact_id)}",
        )

    ###################################################
    # Role
    ###################################################

    def _get_organization_roles_page(
        self,
        organization_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/roles",
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_organization_roles(
        self, organization_id: Union[UUID, str], size: int = 1000
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_organization_roles_page,
            organization_id=organization_id,
            size=size,
        )

    def create_organization_role(
        self, organization_id: Union[UUID, str], body: Dict
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/roles",
            body=self._body_or_empty(body, required=True),
        )

    def get_organization_role(
        self, organization_id: Union[UUID, str], role_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/roles/{validate_uuid(role_id)}",
        )

    def update_organization_role(
        self, organization_id: Union[UUID, str], role_id: Union[UUID, str], body: Dict
    ) -> Dict:
        return self._request_json(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/roles/{validate_uuid(role_id)}",
            body=self._body_or_empty(body, required=True),
        )

    def delete_organization_role(
        self, organization_id: Union[UUID, str], role_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "DELETE",
            f"/organizations/{validate_uuid(organization_id)}/roles/{validate_uuid(role_id)}",
        )
