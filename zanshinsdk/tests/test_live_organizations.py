import inspect
import os
import re
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from zanshinsdk import Client
from zanshinsdk.common.enums import OAuthTargetKind

PAGE_SIZE = 2
MAX_PAGES = 2

# Sources are sampled independently; dependent GETs use IDs from those samples.
RESOURCE_SOURCES = {
    "member_id": ("iter_organization_members", "userId"),
    "email": ("iter_organization_members_invites", "email"),
    "follower_id": ("iter_organization_followers", "id"),
    "following_id": ("iter_organization_following", "id"),
    "contact_id": ("iter_organization_contacts", "id"),
    "role_id": ("iter_organization_roles", "id"),
    "scan_target_id": ("iter_organization_scan_targets", "id"),
    "scan_target_group_id": ("iter_organization_scan_target_groups", "id"),
    "scan_id": ("iter_organization_scan_target_scans", "slot"),
    "alert_id": ("iter_alerts", "id"),
    "document_id": ("iter_documents", "id"),
    "questionnaire_id": ("iter_questionnaires", "id"),
    "questionnaire_schedule_id": ("iter_questionnaire_schedules", "id"),
    "questionnaire_version": ("iter_questionnaire_versions", "version"),
    "assessment_id": ("iter_assessments", "id"),
    "incident_id": ("iter_incidents", "id"),
    "suggestion_id": ("iter_scan_target_suggestions", "id"),
    "business_id": ("iter_businesses", "id"),
    "question_id": ("iter_assessment_questions", "id"),
    "webhook_id": ("iter_organization_webhooks", "id"),
}

READ_METHODS = (
    "get_me",
    "get_invite_request",
    "iter_invites",
    "get_invite",
    "iter_api_keys",
    "iter_organizations",
    "get_organization",
    "get_organization_profile",
    "get_organization_notifications",
    "iter_organization_members",
    "get_organization_member",
    "iter_organization_members_invites",
    "get_organization_member_invite",
    "iter_organization_followers",
    "get_organization_follower",
    "iter_organization_follower_requests",
    "get_organization_follower_request",
    "iter_organization_following",
    "get_organization_following",
    "get_organization_following_request_token",
    "iter_organization_following_tags",
    "iter_organization_following_requests",
    "get_organization_following_request",
    "get_event_names",
    "iter_organization_events",
    "iter_organization_contacts",
    "get_organization_contact",
    "iter_organization_roles",
    "get_organization_role",
    "iter_organization_scan_targets",
    "get_organization_scan_target",
    "iter_scan_target_suggestions",
    "get_scan_target_suggestion",
    "iter_organization_scan_target_tags",
    "get_scan_target_oauth_link",
    "get_scan_target_group_oauth_link",
    "get_gworkspace_oauth_link",
    "iter_organization_scan_target_scans",
    "get_organization_scan_target_scan",
    "iter_organization_scan_target_groups",
    "get_organization_scan_target_group",
    "iter_scan_target_group_compartments",
    "iter_scan_target_group_targets",
    "get_scan_target_group_script",
    "iter_scan_targets_from_group",
    "iter_alerts",
    "iter_following_alerts",
    "iter_grouped_alerts",
    "iter_grouped_following_alerts",
    "iter_grouped_follower_alerts",
    "get_alert",
    "get_organization_alert",
    "iter_alert_comments",
    "iter_alerts_history",
    "iter_alerts_following_history",
    "iter_alert_history",
    "get_attachment",
    "get_attachment_summary",
    "get_attachment_deprecated",
    "iter_documents",
    "get_document",
    "iter_questionnaires",
    "get_questionnaire",
    "iter_questionnaire_elements",
    "get_questionnaire_element",
    "iter_questionnaire_schedules",
    "get_questionnaire_schedule",
    "iter_questionnaire_versions",
    "get_questionnaire_version",
    "iter_questionnaire_version_elements",
    "iter_assessments",
    "get_assessment",
    "get_assessment_grade",
    "get_assessment_history",
    "get_assessment_question_history",
    "iter_assessment_elements",
    "get_assessment_element",
    "iter_assessment_questions",
    "get_assessment_question",
    "iter_assessment_question_comments",
    "iter_assessment_comments",
    "get_assessment_dashboard",
    "get_alert_summary",
    "get_compliance_detail_summary",
    "get_compliance_overtime_summary",
    "get_scan_target_overtime_summary",
    "get_score_detail_summary",
    "get_score_overtime_summary",
    "get_following_compliance_detail_summary",
    "get_following_compliance_overtime_summary",
    "get_following_scan_target_overtime_summary",
    "get_following_score_detail_summary",
    "get_following_score_overtime_summary",
    "get_follower_scan_target_detail_summary",
    "get_follower_scan_target_overtime_summary",
    "get_global_alert_score_summary",
    "get_scan_targets_following_summary",
    "get_scan_target_detail_summary",
    "iter_organization_webhooks",
    "get_organization_webhook",
    "get_organization_webhook_metrics",
    "iter_businesses",
    "get_business",
    "iter_incidents",
    "get_incident",
    "iter_following_incidents",
    "iter_following_organization_incidents",
    "get_following_incident",
)

# These calls need an explicit provider/target choice or may initiate AI work.
LIVE_READ_EXCLUSIONS = {
    "get_oauth_link": "Requires an explicitly selected target",
    "get_provider_oauth_link": "Requires an explicitly selected provider and target",
    "get_assessment_question_summary": "May initiate AI generation",
}

# Some read operations use POST search bodies rather than GET.
READ_POST_PATH = re.compile(
    r"^/(?:"
    r"businesses/search|summaries/alerts/scores|alerts/history(?:/following)?|"
    r"organizations/[^/]+/(?:"
    r"(?:followings/|followers/)?summaries/[a-z/]+|"
    r"(?:followings/|followers/)?alerts(?:/rules)?|"
    r"assessments|summary/assessments|"
    r"incidents|followings/(?:[^/]+/)?incidents"
    r"))$"
)


class _PageLimitReached(Exception):
    pass


@unittest.skipUnless(
    os.getenv("ZANSHIN_LIVE_TESTS") == "1" and os.getenv("ZANSHIN_API_KEY"),
    "Set ZANSHIN_LIVE_TESTS=1 and ZANSHIN_API_KEY to run live tests",
)
class TestLiveOrganizations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = Client(
            profile=None,
            api_key=os.environ["ZANSHIN_API_KEY"],
        )
        cls.addClassCleanup(cls.client.close)
        cls.samples = {}

    def _read(self, method_name, arguments):
        method = getattr(self.client, method_name)
        original_request = self.client._request
        requests = []

        def request(http_method, path, **kwargs):
            self.assertTrue(
                http_method == "GET"
                or (http_method == "POST" and READ_POST_PATH.fullmatch(path)),
                "Live tests must not invoke mutation endpoints",
            )
            if len(requests) == MAX_PAGES:
                raise _PageLimitReached
            params = kwargs.get("params") or {}
            body = kwargs.get("body") or {}
            marker = (
                path,
                params.get("cursor", body.get("cursor")),
                params.get("page"),
            )
            self.assertNotIn(marker, requests, "Pagination repeated a request")
            requests.append(marker)
            response = original_request(http_method, path, **kwargs)
            if "size" in arguments or "page_size" in arguments:
                payload = response.json()
                # Direct arrays are unpaginated responses supported by the SDK.
                if isinstance(payload, list) and "size" in arguments:
                    return response
                self.assertTrue(isinstance(payload, dict), "Expected a page object")
                self.assertTrue(
                    isinstance(payload.get("data"), list), "Expected a data array"
                )
                size = arguments.get("size", arguments.get("page_size"))
                self.assertLessEqual(len(payload["data"]), size)
            return response

        with patch.object(self.client, "_request", side_effect=request):
            if not method_name.startswith("iter_"):
                return method(**arguments)
            items = []
            iterator = iter(method(**arguments))
            try:
                for item in iterator:
                    self.assertTrue(
                        isinstance(item, (dict, str)), "Unexpected listing item type"
                    )
                    items.append(item)
            except _PageLimitReached:
                pass
            finally:
                close = getattr(iterator, "close", None)
                if close is not None:
                    close()
            self.assertGreater(len(requests), 0)
            return items

    def _sample(self, method_name):
        if method_name not in self.samples:
            self.samples[method_name] = self._read(
                method_name, self._arguments(method_name)
            )
        return self.samples[method_name]

    def _resource(self, method_name, field="id", kinds=None):
        items = self._sample(method_name)
        if kinds is not None:
            items = [item for item in items if item.get("kind") in kinds]
        if not items:
            self.skipTest(f"No matching resource in first two pages of {method_name}")
        self.assertTrue(isinstance(items[0], dict), "Expected a resource object")
        self.assertTrue(
            field in items[0],
            f"{method_name}: expected identifier field {field!r}; "
            f"available fields: {', '.join(sorted(items[0]))}",
        )
        self.assertIsNotNone(items[0][field])
        return items[0][field]

    def _organization_id(self):
        configured_id = os.getenv("ZANSHIN_LIVE_ORGANIZATION_ID")
        if configured_id:
            return configured_id
        name = os.getenv("ZANSHIN_LIVE_ORGANIZATION_NAME", "Nice Rock")
        matches = [
            item
            for item in self._sample("iter_organizations")
            if item.get("name") == name
        ]
        self.assertEqual(
            len(matches),
            1,
            f"{name} must occur exactly once in the first two pages; "
            "otherwise set ZANSHIN_LIVE_ORGANIZATION_ID",
        )
        return matches[0]["id"]

    def _argument(self, method_name, name):
        if name == "organization_id":
            return self._organization_id()
        if name == "search_term":
            value = os.getenv("ZANSHIN_LIVE_BUSINESS_SEARCH_TERM")
            if not value:
                self.skipTest(
                    "Set ZANSHIN_LIVE_BUSINESS_SEARCH_TERM to search businesses"
                )
            return value
        if name == "body":
            if method_name == "iter_assessments":
                return {"questionnaireIds": [], "statuses": [], "senderIds": []}
            body = {}
            if method_name.endswith("_summary"):
                if "_overtime_" in method_name:
                    today = datetime.now(timezone.utc).date()
                    body["dates"] = [
                        (today - timedelta(days=1)).isoformat(),
                        today.isoformat(),
                    ]
                if "_compliance_" in method_name:
                    body["compliance"] = {"id": "ciscontrols", "version": "8.0"}
            return body
        if name == "attachment_id":
            value = os.getenv("ZANSHIN_LIVE_ATTACHMENT_ID")
            if not value:
                self.skipTest(
                    "Set ZANSHIN_LIVE_ATTACHMENT_ID to test existing attachments"
                )
            return value
        if name == "incident_id" and method_name == "get_following_incident":
            return self._resource("iter_following_organization_incidents")
        if name == "token":
            source = (
                "iter_invites"
                if method_name == "get_invite"
                else "iter_organization_follower_requests"
            )
            return self._resource(source, "token")
        if (
            method_name == "get_organization_following_request"
            and name == "following_id"
        ):
            return self._resource("iter_organization_following_requests")
        if name == "element_id":
            source = (
                "iter_questionnaire_elements"
                if method_name == "get_questionnaire_element"
                else "iter_assessment_elements"
            )
            return self._resource(source)
        if name == "scan_target_id" and method_name in (
            "get_scan_target_oauth_link",
            "get_gworkspace_oauth_link",
        ):
            kinds = (
                {"GWORKSPACE"}
                if method_name == "get_gworkspace_oauth_link"
                else {kind.value for kind in OAuthTargetKind}
            )
            return self._resource("iter_organization_scan_targets", kinds=kinds)
        if name == "scan_target_group_id":
            kinds = None
            if method_name == "get_scan_target_group_oauth_link":
                kinds = {"BITBUCKET", "GITLAB"}
            elif method_name in (
                "get_scan_target_group_script",
                "iter_scan_target_group_compartments",
            ):
                kinds = {"ORACLE"}
            return self._resource("iter_organization_scan_target_groups", kinds=kinds)
        source, field = RESOURCE_SOURCES[name]
        return self._resource(source, field)

    def _arguments(self, method_name):
        arguments = {}
        parameters = inspect.signature(getattr(Client, method_name)).parameters
        for name, parameter in parameters.items():
            if name == "self":
                continue
            if parameter.default is inspect.Parameter.empty:
                arguments[name] = self._argument(method_name, name)
        if "size" in parameters:
            arguments["size"] = PAGE_SIZE
        elif "page_size" in parameters:
            # The individual-alert history endpoint enforces a minimum of 100.
            arguments["page_size"] = (
                100 if method_name == "iter_alert_history" else PAGE_SIZE
            )
        if "body" in parameters and (
            method_name.endswith("_summary") or method_name == "iter_assessments"
        ):
            arguments["body"] = self._argument(method_name, "body")
        return arguments

    def _check_method(self, method_name):
        arguments = self._arguments(method_name)
        result = self._read(method_name, arguments)
        if method_name.startswith("iter_"):
            self.assertIsInstance(result, list)
            return
        if method_name == "get_organization_following_request_token":
            self.assertTrue(
                isinstance(result, dict) or (isinstance(result, str) and bool(result)),
                "Expected a token string or JSON object",
            )
        elif method_name in (
            "get_event_names",
            "get_assessment_history",
            "get_assessment_question_history",
        ):
            self.assertTrue(
                isinstance(result, (dict, list)), "Expected a JSON object or array"
            )
        else:
            self.assertTrue(isinstance(result, dict), "Expected a JSON object")
        if method_name == "get_organization":
            self.assertEqual(result["id"], arguments["organization_id"])
            self.assertTrue(
                isinstance(result.get("name"), str) and bool(result["name"]),
                "Expected a non-empty organization name",
            )
            expected_name = os.getenv("ZANSHIN_LIVE_ORGANIZATION_NAME")
            if expected_name:
                self.assertEqual(result["name"], expected_name)


def _live_test(method_name):
    def test(self):
        self._check_method(method_name)

    test.__name__ = f"test_{method_name}"
    return test


for _method_name in READ_METHODS:
    setattr(TestLiveOrganizations, f"test_{_method_name}", _live_test(_method_name))
