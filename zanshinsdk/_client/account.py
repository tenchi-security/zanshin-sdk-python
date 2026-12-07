from __future__ import annotations

from typing import Dict, Iterator, Optional, Union
from uuid import UUID

from zanshinsdk.common.validators import validate_class, validate_int, validate_uuid


class _AccountEndpoints:
    ###################################################
    # Account
    ###################################################

    def get_me(self) -> Dict:
        """
        Returns the details of the user account that owns the API key used by this Connection instance as per.
        <https://api.zanshin.tenchisecurity.com/#operation/getMe>
        :return: a dict representing the user
        """
        return self._request("GET", "/me").json()

    def update_me(
        self, name: Optional[str] = None, picture: Optional[str] = None
    ) -> Dict:
        body = {}
        if name is not None:
            body["name"] = validate_class(name, str)
        if picture is not None:
            body["picture"] = validate_class(picture, str)
        return self._request("PUT", "/me", body=body).json()

    ###################################################
    # Account Invites
    ###################################################

    def _get_invite_page(self, cursor: Optional[str] = None, size: int = 1000) -> Dict:
        """
        Internal method to get a page of the invites of current logged user.
        <https://api.zanshin.tenchisecurity.com/#operation/getInvites>
        :param cursor: the cursor for pagination
        :param size: the number of items per page
        :return: a dict representing the page of invites
        """
        validate_int(size, min_value=1, required=True)
        params = {"size": size}
        if cursor:
            validate_class(cursor, str)
            params["cursor"] = cursor
        return self._request("GET", "/me/invites", params=params).json()

    def iter_invites(self, size: int = 1000) -> Iterator[Dict]:
        """
        Iterates over the invites of current logged user.
        <https://api.zanshin.tenchisecurity.com/#operation/getInvites>
        :param size: the number of items per page
        :return: an iterator over the invites objects
        """
        return self._paginate(self._get_invite_page, size=size)

    def get_invite(self, token: str) -> Dict:
        """
        Gets a specific invitation details, it only works if the invitation was made for the current logged user.
        <https://api.zanshin.tenchisecurity.com/#operation/getInviteById>
        :param token: the token of the invite
        :return: a dict representing the user invite
        """
        return self._request("GET", f"/me/invites/{validate_class(token, str)}").json()

    def accept_invite(self, token: str) -> Dict:
        """
        Accepts an invitation with the informed ID, it only works if the user accepting the invitation is the user that
        received the invitation.
        <https://api.zanshin.tenchisecurity.com/#operation/acceptInviteById>
        :param token: the token of the invite
        :return: a dict representing the organization of this invite
        """
        return self._request(
            "POST", f"/me/invites/{validate_class(token, str)}/accept"
        ).json()

    def decline_invite(self, token: str) -> Dict:
        return self._request(
            "POST", f"/me/invites/{validate_class(token, str)}/decline"
        ).json()

    def request_invite_access(self) -> Dict:
        return self._request("POST", "/me/invites/requests").json()

    def get_invite_request(self) -> Dict:
        """Get the current user's organization invitation request."""
        return self._request("GET", "/me/invites/requests").json()

    ###################################################
    # Account API key
    ###################################################

    def _get_api_keys_page(
        self, cursor: Optional[str] = None, size: int = 1000
    ) -> Dict:
        """
        Internal method to get a page of the API keys of current logged user.
        <https://api.zanshin.tenchisecurity.com/#operation/getMyApiKeys>
        :param cursor: the cursor for pagination
        :param size: the number of items per page
        :return: a dict representing the page of API keys
        """
        validate_int(size, min_value=1, required=True)
        params = {"size": size}
        if cursor:
            validate_class(cursor, str)
            params["cursor"] = cursor
        return self._request("GET", "/me/apikeys", params=params).json()

    def iter_api_keys(self, size: int = 1000) -> Iterator[Dict]:
        """
        Iterates over the API keys of current logged user.
        <https://api.zanshin.tenchisecurity.com/#operation/getMyApiKeys>
        :param size: the number of items per page
        :return: an iterator over the api keys objects
        """
        return self._paginate(self._get_api_keys_page, size=size)

    def create_api_key(self, name: Optional[str]) -> Dict:
        """
        Creates a new API key for the current logged user, API Keys can be used to interact with the zanshin api
        directly on behalf of that user.
        <https://api.zanshin.tenchisecurity.com/#operation/createApiKeys>
        :param name: the Name of your new API key
        :return: a dict representing the user api key
        """
        body = {"name": name}
        return self._request("POST", "/me/apikeys", body=body).json()

    def delete_api_key(self, api_key_id: Union[UUID, str]) -> bool:
        """
        Deletes a given API key by its id, it will only work if the informed ID belongs to the current logged user.
        <https://api.zanshin.tenchisecurity.com/#operation/deleteApiKey>
        :param api_key_id: the ID of the API key
        :return: a boolean if success
        """
        return self._request(
            "DELETE", f"/me/apikeys/{validate_uuid(api_key_id)}"
        ).json()
