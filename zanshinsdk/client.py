from __future__ import annotations

import logging
import re
from configparser import RawConfigParser
from contextvars import ContextVar
from itertools import islice
from os import environ
from os.path import isfile
from pathlib import Path
from types import TracebackType
from typing import Any, Callable, Dict, Iterable, Iterator, Optional
from urllib.parse import unquote, urlparse

import httpx

from zanshinsdk._client.account import _AccountEndpoints
from zanshinsdk._client.alert_history import _AlertHistoryEndpoints
from zanshinsdk._client.alerts import _AlertEndpoints
from zanshinsdk._client.businesses import _BusinessEndpoints
from zanshinsdk._client.documents import _DocumentEndpoints
from zanshinsdk._client.incidents import _IncidentEndpoints
from zanshinsdk._client.oauth import _OAuthEndpoints
from zanshinsdk._client.onboarding import _OnboardingEndpoints
from zanshinsdk._client.organizations import _OrganizationEndpoints
from zanshinsdk._client.questionnaires import _QuestionnaireEndpoints
from zanshinsdk._client.scan_targets import (
    DAILY,
    WEEKLY,
    ScanTargetSchedule,
    _ScanTargetEndpoints,
)
from zanshinsdk._client.summaries import _SummaryEndpoints
from zanshinsdk._client.webhooks import _WebhookEndpoints
from zanshinsdk.common.enums import (  # noqa: F401
    AlertOrder,
    AlertSeverity,
    AlertsOrderOpts,
    AlertState,
    Day,
    Frequency,
    GroupedAlertOrder,
    GroupedAlertOrderOpts,
    Language,
    Languages,
    Role,
    Roles,
    ScanTargetGroupKind,
    ScanTargetKind,
    SortOpts,
    SortOrder,
    TimeOfDay,
)

# Retained for callers importing credential classes from zanshinsdk.client.
from zanshinsdk.common.targets import (  # noqa: F401
    ScanTargetAWS,
    ScanTargetAZURE,
    ScanTargetBITBUCKET,
    ScanTargetDOMAIN,
    ScanTargetGCP,
    ScanTargetGITHUB,
    ScanTargetGITLAB,
    ScanTargetGroupCredentialListORACLE,
    ScanTargetGWORKSPACE,
    ScanTargetHUAWEI,
    ScanTargetJIRA,
    ScanTargetMS365,
    ScanTargetORACLE,
    ScanTargetSALESFORCE,
    ScanTargetSLACK,
    ScanTargetZENDESK,
)
from zanshinsdk.common.validators import (  # noqa: F401
    validate_base_alert_filter,
    validate_class,
    validate_date,
    validate_int,
    validate_uuid,
)
from zanshinsdk.version import __version__ as sdk_version

CONFIG_DIR = Path.home() / ".tenchi"
CONFIG_FILE = CONFIG_DIR / "config"

_SDK_HTTPX_LOGGING = ContextVar("zanshin_sdk_httpx_logging", default=False)


class _SDKHTTPXLogFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if _SDK_HTTPX_LOGGING.get():
            record.msg = "Zanshin API HTTP request"
            record.args = ()
            record.exc_info = None
            record.exc_text = None
            record.stack_info = None
        return True


# Install once on module import, without changing HTTPX's levels or handlers.
# The context marker scopes redaction to this SDK's synchronous transport calls.
logging.getLogger("httpx").addFilter(_SDKHTTPXLogFilter())


class Client(
    _AccountEndpoints,
    _OrganizationEndpoints,
    _ScanTargetEndpoints,
    _AlertEndpoints,
    _AlertHistoryEndpoints,
    _BusinessEndpoints,
    _DocumentEndpoints,
    _IncidentEndpoints,
    _OAuthEndpoints,
    _QuestionnaireEndpoints,
    _WebhookEndpoints,
    _SummaryEndpoints,
    _OnboardingEndpoints,
):
    def __init__(
        self,
        profile: Optional[str] = "default",
        api_key: Optional[str] = None,
        api_url: Optional[str] = None,
        user_agent: Optional[str] = None,
        proxy_url: Optional[str] = None,
        verify: httpx._types.VerifyTypes = True,
    ):
        """
        Initialize a new connection to the Zanshin API
        :param profile: which configuration file section to use for settings, or None to ignore configuration file
        :param api_key: optional override of the API key to use
        :param api_url: optional override of the base URL of the Zanshin API to use
        :param user_agent: optional addition of the user agent to use in requests performed
        :param proxy_url: optional URL indicating which proxy server to use, or None for direct connections to the API
        :verify: optional parameter to control how SSL connections are verified as per the parameter of the same name in the constructor of :httpx:Client
        """
        self._client = None
        self._logger: logging.Logger = logging.getLogger("zanshinsdk")

        (
            api_key,
            api_url,
            user_agent,
            proxy_url,
        ) = self._get_config_from_env_if_not_exists(
            api_key=api_key, api_url=api_url, user_agent=user_agent, proxy_url=proxy_url
        )

        # read configuration file if no env variable is set
        if (
            profile
            and isfile(CONFIG_FILE)
            or all(value is None for value in [api_key, api_url, user_agent])
        ):
            parser = RawConfigParser()
            parser.read(str(CONFIG_FILE))
            if not parser.has_section(profile):
                raise ValueError(f"profile {profile} not found in {CONFIG_FILE}")
        else:
            parser = None

        # set API key
        if api_key:
            self._api_key = api_key
        elif parser and parser.get(profile, "api_key", fallback=None):
            self._api_key = parser.get(profile, "api_key")
        else:
            raise ValueError("no API key found")

        # set API URL
        if api_url is not None:
            self._api_url = api_url
        elif parser and parser.get(profile, "api_url", fallback=None):
            self._api_url = parser.get(profile, "api_url")
        else:
            self._api_url = "https://api.zanshin.tenchisecurity.com"

        self.api_url = self._api_url

        # set proxy URL
        if proxy_url:
            self._proxy_url = proxy_url
        elif parser and parser.get(profile, "proxy_url", fallback=None):
            self._proxy_url = parser.get(profile, "proxy_url")
        else:
            self._proxy_url = None

        if self._proxy_url:
            parsed = urlparse(self._proxy_url)
            if (
                parsed.scheme not in ("http", "https")
                or not parsed.hostname
                or (parsed.password and not parsed.username)
                or (parsed.port and (parsed.port <= 0 or parsed.port > 65535))
            ):
                raise ValueError(f"Invalid proxy URL: {self._proxy_url}")

        # set user-agent
        if user_agent:
            self._user_agent = f"{user_agent} (Zanshin Python SDK v{sdk_version})"
        elif parser and parser.get(profile, "user_agent", fallback=None):
            self._user_agent = f"{parser.get(profile, 'user_agent')} (Zanshin Python SDK v{sdk_version})"
        else:
            self._user_agent = f"Zanshin Python SDK v{sdk_version}"

        # set verify
        self._verify = verify

        self._update_client()

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._client.close()

    def __enter__(self) -> Client:
        return self

    def __exit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc_value: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        self.close()

    def _get_config_from_env_if_not_exists(
        self, api_key: str, api_url: str, user_agent: str, proxy_url: str
    ):
        """
        If api_key, api_url_, proxy_url, or user_agent are not set, try to get them from Environment Variables
        If any configuration value is set, ignore the Environment Variables
        """
        env_zanshin_api_key = (
            environ["ZANSHIN_API_KEY"] if "ZANSHIN_API_KEY" in environ else None
        )
        env_zanshin_api_url = (
            environ["ZANSHIN_API_URL"] if "ZANSHIN_API_URL" in environ else None
        )
        env_zanshin_user_agent = (
            environ["ZANSHIN_USER_AGENT"] if "ZANSHIN_USER_AGENT" in environ else None
        )
        if "HTTPS_PROXY" in environ:
            env_proxy_url = environ["HTTPS_PROXY"]
        elif "HTTP_PROXY" in environ:
            env_proxy_url = environ["HTTP_PROXY"]
        else:
            env_proxy_url = None

        if not api_key and env_zanshin_api_key:
            api_key = env_zanshin_api_key
        if api_url is None and env_zanshin_api_url is not None:
            api_url = env_zanshin_api_url
        if not user_agent and env_zanshin_user_agent:
            user_agent = env_zanshin_user_agent
        if not proxy_url and env_proxy_url:
            proxy_url = env_proxy_url
        return api_key, api_url, user_agent, proxy_url

    def _update_client(self):
        """
        Internal method to create a new pre-configured httpx Client instance when one of the relevant settings
        is changed (API key, proxy URL or user-agent).
        """
        try:
            if self._client:
                self._client.close()
        except AttributeError:
            pass
        finally:
            self._client = httpx.Client(
                proxy=self._proxy_url,
                timeout=60,
                verify=self._verify,
                follow_redirects=False,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Accept-Encoding": "gzip, deflate",
                    "User-Agent": self.user_agent,
                    "Accept": "application/json",
                },
            )

    @property
    def api_url(self) -> str:
        return self._api_url

    @api_url.setter
    def api_url(self, new_api_url: str) -> None:
        if new_api_url is None:
            raise ValueError("API URL cannot be null")

        try:
            if not isinstance(new_api_url, str):
                raise ValueError
            parsed = urlparse(new_api_url)
            if (
                parsed.scheme not in ("http", "https")
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
                or (parsed.port is not None and not 0 < parsed.port <= 65535)
                or parsed.netloc.endswith(":")
                or "%" in parsed.netloc
                or "?" in new_api_url
                or "#" in new_api_url
                or "\\" in new_api_url
                or any(
                    char.isspace() or ord(char) <= 32 or ord(char) == 127
                    for char in new_api_url
                )
            ):
                raise ValueError
            self._validate_request_path(parsed.path or "/")
            normalized = str(httpx.URL(new_api_url)).rstrip("/")
        except (ValueError, httpx.InvalidURL):
            # A malformed endpoint may contain credentials. Never echo it.
            raise ValueError("Invalid API URL") from None
        self._api_url = normalized

    @property
    def api_key(self) -> str:
        return self._api_key

    @api_key.setter
    def api_key(self, new_api_key: str) -> None:
        self._api_key = new_api_key
        self._update_client()

    @property
    def proxy_url(self) -> str:
        return self._proxy_url

    @proxy_url.setter
    def proxy_url(self, new_proxy_url: Optional[str]) -> None:
        if new_proxy_url is None:
            self._proxy_url = None
        elif new_proxy_url != self._proxy_url:
            parsed = urlparse(new_proxy_url)
            if (
                parsed.scheme not in ("http", "https")
                or not parsed.hostname
                or (parsed.password and not parsed.username)
                or (parsed.port and (parsed.port <= 0 or parsed.port > 65535))
            ):
                raise ValueError(f"Invalid proxy URL: {new_proxy_url}")
            self._proxy_url = new_proxy_url
        self._update_client()

    @property
    def user_agent(self) -> str:
        return self._user_agent

    @user_agent.setter
    def user_agent(self, new_user_agent: str) -> None:
        self._user_agent = f"{new_user_agent} (Zanshin Python SDK v{sdk_version})"
        self._update_client()

    def _get_sanitized_proxy_url(self) -> Optional[str]:
        """
        Returns a sanitized proxy URL that doesn't expose a password, if one is present.
        :return:
        """
        if self.proxy_url:
            url = urlparse(self.proxy_url)
            proxy_url = f"{url.scheme}://"
            if url.username:
                proxy_url += url.username
                if url.password:
                    proxy_url += ":***"
                proxy_url += "@"
            proxy_url += url.hostname
            if url.port:
                proxy_url += f":{url.port}"
            return proxy_url
        else:
            return None

    @staticmethod
    def _validate_request_path(path: str) -> None:
        if not isinstance(path, str):
            raise TypeError("API path must be a string")
        if (
            not path.startswith("/")
            or path.startswith("//")
            or "#" in path
            or "\\" in path
            or any(
                char.isspace() or ord(char) <= 32 or ord(char) == 127 for char in path
            )
        ):
            raise ValueError("API path must be an origin-relative path")
        decoded = path.split("?", 1)[0]
        while True:
            if (
                "//" in decoded
                or "\\" in decoded
                or "?" in decoded
                or "#" in decoded
                or re.search(r"%(?![0-9a-fA-F]{2})", decoded)
                or any(
                    char.isspace() or ord(char) <= 32 or ord(char) == 127
                    for char in decoded
                )
                or any(part in (".", "..") for part in decoded.split("/"))
            ):
                raise ValueError("API path contains an unsafe path component")
            unquoted = unquote(decoded, errors="strict")
            if unquoted.count("/") != decoded.count("/"):
                raise ValueError("Encoded API path separators are forbidden")
            if unquoted == decoded:
                return
            decoded = unquoted

    def request(
        self,
        method: str,
        path: str,
        params=None,
        body=None,
        timeout=None,
        max_response_bytes: int = 16 * 1024 * 1024,
    ) -> httpx.Response:
        """Send an authenticated synchronous request to the configured API.

        :param method: HTTP method
        :param path: origin-relative path beginning with a single slash; existing
            query strings are supported, but prefer params for new callers
        :param params: query parameters accepted by HTTPX
        :param body: JSON-serializable request body
        :param timeout: HTTPX timeout override; None retains the client's timeout
        :param max_response_bytes: decoded response limit, from 1 byte to 64 MiB
        :return: unparsed httpx.Response, including bytes and empty responses

        Redirects are not followed and requests are never retried. HTTP status
        errors and transport/timeouts propagate as HTTPX exceptions. External
        artifact URLs require a separate, independently authenticated client.
        """
        if (
            type(max_response_bytes) is not int
            or not 1 <= max_response_bytes <= 64 * 1024 * 1024
        ):
            raise ValueError("Invalid API response size limit")
        return self._request(
            method,
            path,
            params=params,
            body=body,
            timeout=timeout,
            max_response_bytes=max_response_bytes,
        )

    def download_onboarding_artifact(
        self,
        url: str,
        *,
        allowed_hosts: Iterable[str],
        max_response_bytes: int = 16 * 1024 * 1024,
    ) -> httpx.Response:
        """Download an API-issued HTTPS artifact without forwarding API credentials.

        Hosts are an explicit integration allowlist, optionally with a leading
        ``*.`` for a DNS subdomain. Redirects and ambient proxy credentials are
        disabled. Presigned query values are redacted from HTTPX logs.
        """
        if (
            not isinstance(url, str)
            or any(ord(char) <= 32 or ord(char) >= 127 for char in url)
            or "\\" in url
            or type(max_response_bytes) is not int
            or not 1 <= max_response_bytes <= 64 * 1024 * 1024
        ):
            raise ValueError("Invalid onboarding artifact URL or size limit")
        try:
            parsed = urlparse(url)
            valid = (
                parsed.scheme == "https"
                and parsed.hostname
                and parsed.username is None
                and parsed.password is None
                and "#" not in url
                and parsed.port in (None, 443)
                and not parsed.netloc.endswith(":")
                and "%" not in parsed.netloc
            )
        except ValueError:
            raise ValueError("Invalid onboarding artifact URL") from None
        try:
            hosts = list(islice(allowed_hosts, 33))
        except TypeError:
            raise ValueError("Invalid onboarding artifact host allowlist") from None
        pattern = r"(?:\*\.)?[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.[a-z]{2,63}"
        if (
            not valid
            or not hosts
            or len(hosts) > 32
            or any(
                not isinstance(host, str) or not re.fullmatch(pattern, host)
                for host in hosts
            )
        ):
            raise ValueError("Invalid onboarding artifact host allowlist")
        if not any(
            parsed.hostname == host
            or (host.startswith("*.") and parsed.hostname.endswith(host[1:]))
            for host in hosts
        ):
            raise ValueError("Onboarding artifact host is not allowed")
        token = _SDK_HTTPX_LOGGING.set(True)
        try:
            with httpx.Client(
                follow_redirects=False, trust_env=False, timeout=60
            ) as client:
                with client.stream("GET", url) as response:
                    return self._bounded_response(response, max_response_bytes)
        finally:
            _SDK_HTTPX_LOGGING.reset(token)

    @staticmethod
    def _bounded_response(streamed, max_response_bytes):
        streamed.raise_for_status()
        content = bytearray()
        for chunk in streamed.iter_bytes(chunk_size=65536):
            content.extend(chunk)
            if len(content) > max_response_bytes:
                raise ValueError("API response exceeds its size limit")
        headers = dict(streamed.headers)
        headers.pop("content-encoding", None)
        headers["content-length"] = str(len(content))
        return httpx.Response(
            streamed.status_code,
            headers=headers,
            content=bytes(content),
            request=streamed.request,
            extensions=streamed.extensions,
        )

    def _request(
        self,
        method: str,
        path: str,
        params=None,
        body=None,
        timeout=None,
        max_response_bytes=None,
    ) -> httpx.Response:
        """
        Internal method to simplify calling requests
        :param method: HTTP method to pass along to httpx.Client.request
        :param path: API path to access
        :param params: parameters to pass along to httpx.Client.request
        :param body: request body to pass along to httpx.Client.request
        :return: the requests.Response object returned by httpx.Client.request
        """

        self._validate_request_path(path)
        kwargs = {} if timeout is None else {"timeout": timeout}
        token = _SDK_HTTPX_LOGGING.set(True)
        try:
            if max_response_bytes is None:
                response = self._client.request(
                    method=method,
                    url=self.api_url + path,
                    params=params,
                    json=body,
                    follow_redirects=False,
                    **kwargs,
                )
            else:
                with self._client.stream(
                    method,
                    self.api_url + path,
                    params=params,
                    json=body,
                    follow_redirects=False,
                    **kwargs,
                ) as streamed:
                    response = self._bounded_response(streamed, max_response_bytes)
        finally:
            _SDK_HTTPX_LOGGING.reset(token)
        # Paths and query strings can contain invitation tokens or credentials.
        self._logger.debug("API response status code %d", response.status_code)
        response.raise_for_status()
        return response

    def _paginate(
        self, fetch_func: Callable[..., Any], size: int = 1000, **kwargs
    ) -> Iterator[Any]:
        """
        A generalized helper to handle API pagination.
        :param fetch_func: The specific internal method to call for a page of data.
        :param size: the number of items per page
        :param kwargs: Additional arguments to pass to the fetch_func (e.g., organization_id).
        """

        def checked_cursor(value):
            if value is None or value == "":
                return None
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid pagination cursor")
            return value

        parameters = dict(kwargs)
        cursor = checked_cursor(parameters.get("cursor"))
        seen = set()
        if cursor is not None:
            seen.add(cursor)

        while True:
            page = fetch_func(size=size, **parameters)
            if isinstance(page, list):
                yield from page
                return
            if not isinstance(page, dict):
                raise ValueError("Invalid pagination response")
            data = page.get("data", [])
            if not isinstance(data, list):
                raise ValueError("Invalid pagination data")
            cursor = checked_cursor(page.get("cursor"))
            if cursor in seen:
                raise ValueError("Repeated pagination cursor")
            if cursor is not None:
                seen.add(cursor)
            # Empty pages can still have a continuation cursor. Validate the
            # entire page before yielding so malformed/repeated pages fail closed.
            yield from data
            if cursor is None:
                return
            parameters["cursor"] = cursor

    def _page_params(self, cursor: Optional[str] = None, size: int = 1000) -> Dict:
        validate_int(size, min_value=1, required=True)
        params = {"size": size}
        if cursor:
            validate_class(cursor, str)
            params["cursor"] = cursor
        return params

    def _body_or_empty(
        self, body: Optional[Dict] = None, required: bool = False
    ) -> Dict:
        if body is None:
            if required:
                raise ValueError("required body parameter missing")
            return {}
        validate_class(body, dict)
        return body

    def _request_json(
        self,
        method: str,
        path: str,
        params: Optional[Dict] = None,
        body: Optional[Dict] = None,
    ) -> Dict:
        return self._request(method, path, params=params, body=body).json()

    def __repr__(self):
        return (
            f"Connection(api_url='{self.api_url}', api_key='***{self._api_key[-6:]}', "
            f"user_agent='{self.user_agent}', proxy_url='{self._get_sanitized_proxy_url()}')"
        )
