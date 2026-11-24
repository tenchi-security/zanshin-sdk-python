import unittest
from unittest.mock import Mock, patch

import zanshinsdk

ORG = "11111111-1111-4111-8111-111111111111"
ITEM = "22222222-2222-4222-8222-222222222222"
OTHER = "33333333-3333-4333-8333-333333333333"
PAYLOAD = {"name": "Updated"}


class TestAPIContract(unittest.TestCase):
    def setUp(self):
        with patch.dict("zanshinsdk.client.environ", {}, clear=True):
            self.client = zanshinsdk.Client(
                profile=None, api_key="test", api_url="https://api.example.test"
            )
        self.response = Mock()
        self.response.json.return_value = {"id": ITEM}
        self.client._request = Mock(return_value=self.response)

    def tearDown(self):
        self.client._client.close()

    def assert_json_route(self, name, args, method, path, body=None, params=None):
        result = getattr(self.client, name)(*args)
        self.assertEqual(result, {"id": ITEM})
        self.client._request.assert_called_once_with(
            method, path, params=params, body=body
        )
        self.client._request.reset_mock()

    def assert_direct_json_route(self, name, args, method, path, **request_options):
        result = getattr(self.client, name)(*args)
        self.assertEqual(result, {"id": ITEM})
        self.client._request.assert_called_once_with(method, path, **request_options)
        self.client._request.reset_mock()

    def test_organization_relationship_and_profile_routes(self):
        cases = [
            ("request_invite_access", (), "POST", "/me/invites/requests", {}),
            (
                "get_organization_profile",
                (ORG,),
                "GET",
                f"/organizations/{ORG}/profile",
                {},
            ),
            (
                "update_organization_profile",
                (ORG, PAYLOAD),
                "PUT",
                f"/organizations/{ORG}/profile",
                {"body": PAYLOAD},
            ),
            (
                "get_organization_follower",
                (ORG, ITEM),
                "GET",
                f"/organizations/{ORG}/followers/{ITEM}",
                {},
            ),
            (
                "update_organization_follower",
                (ORG, ITEM, PAYLOAD),
                "PUT",
                f"/organizations/{ORG}/followers/{ITEM}",
                {"body": PAYLOAD},
            ),
            (
                "accept_organization_follower_request",
                (ORG, ITEM),
                "POST",
                f"/organizations/{ORG}/followers/{ITEM}/requests/accept",
                {},
            ),
            (
                "decline_organization_follower_request",
                (ORG, ITEM),
                "POST",
                f"/organizations/{ORG}/followers/{ITEM}/requests/decline",
                {},
            ),
            (
                "get_organization_following",
                (ORG, ITEM),
                "GET",
                f"/organizations/{ORG}/following/{ITEM}",
                {},
            ),
            (
                "update_organization_following",
                (ORG, ITEM, PAYLOAD),
                "PUT",
                f"/organizations/{ORG}/following/{ITEM}",
                {"body": PAYLOAD},
            ),
            (
                "get_organization_following_request_token",
                (ORG,),
                "GET",
                f"/organizations/{ORG}/following/requests/token",
                {},
            ),
            (
                "create_organization_following_request",
                (ORG, PAYLOAD),
                "POST",
                f"/organizations/{ORG}/following/requests",
                {"body": PAYLOAD},
            ),
            (
                "get_organization_alert",
                (ORG, ITEM),
                "GET",
                f"/organizations/{ORG}/alerts/{ITEM}",
                {},
            ),
            (
                "create_organization_alert_comment",
                (ORG, ITEM, "reviewed"),
                "POST",
                f"/organizations/{ORG}/alerts/{ITEM}/comments",
                {"body": {"comment": "reviewed"}},
            ),
        ]
        for name, args, method, path, request_options in cases:
            with self.subTest(operation=name):
                self.assert_direct_json_route(
                    name, args, method, path, **request_options
                )

    def test_tag_and_group_target_iterators_return_api_items(self):
        cases = [
            (
                "iter_organization_following_tags",
                f"/organizations/{ORG}/following/tags",
                ["critical"],
            ),
            (
                "iter_organization_scan_target_tags",
                f"/organizations/{ORG}/scantargets/tags",
                ["production"],
            ),
            (
                "iter_scan_target_group_targets",
                f"/organizations/{ORG}/scantargetgroups/{ITEM}/targets",
                [{"id": OTHER}],
            ),
        ]
        for name, path, data in cases:
            with self.subTest(operation=name):
                self.response.json.return_value = data
                args = (
                    (ORG, ITEM) if name == "iter_scan_target_group_targets" else (ORG,)
                )
                self.assertEqual(list(getattr(self.client, name)(*args)), data)
                self.client._request.assert_called_once_with("GET", path)
                self.client._request.reset_mock()

    def test_existing_paginated_lists_pass_cursor_and_size(self):
        cases = [
            ("_get_invite_page", (), "/me/invites"),
            ("_get_api_keys_page", (), "/me/apikeys"),
            ("_get_organizations_page", (), "/organizations"),
            ("_get_organization_members_page", (ORG,), f"/organizations/{ORG}/members"),
            (
                "_get_organization_members_invites_page",
                (ORG,),
                f"/organizations/{ORG}/invites",
            ),
            (
                "_get_organization_follower_page",
                (ORG,),
                f"/organizations/{ORG}/followers",
            ),
            (
                "_get_organization_follower_request_page",
                (ORG,),
                f"/organizations/{ORG}/followers/requests",
            ),
            (
                "_get_organization_following_page",
                (ORG,),
                f"/organizations/{ORG}/following",
            ),
            (
                "_get_organization_scan_targets_page",
                (ORG,),
                f"/organizations/{ORG}/scantargets",
            ),
            (
                "_get_organization_scan_target_groups_page",
                (ORG,),
                f"/organizations/{ORG}/scantargetgroups",
            ),
        ]
        for name, args, path in cases:
            with self.subTest(operation=name):
                result = getattr(self.client, name)(*args, cursor="next", size=25)
                self.assertEqual(result, {"id": ITEM})
                self.client._request.assert_called_once_with(
                    "GET", path, params={"size": 25, "cursor": "next"}
                )
                self.client._request.reset_mock()

    def test_attachment_document_event_contact_and_role_routes(self):
        cases = [
            ("create_attachment", (PAYLOAD,), "POST", "/attachments", PAYLOAD),
            ("get_attachment", (ITEM,), "GET", f"/attachments/{ITEM}", None),
            (
                "create_attachment_deprecated",
                (PAYLOAD,),
                "POST",
                "/attachment",
                PAYLOAD,
            ),
            ("get_attachment_deprecated", (ITEM,), "GET", f"/attachment/{ITEM}", None),
            ("get_document", (ITEM,), "GET", f"/me/documents/{ITEM}", None),
            ("delete_document", (ITEM,), "DELETE", f"/me/documents/{ITEM}", None),
            ("get_event_names", (), "GET", "/events/names", None),
            (
                "create_organization_contact",
                (ORG, PAYLOAD),
                "POST",
                f"/organizations/{ORG}/contacts",
                PAYLOAD,
            ),
            (
                "get_organization_contact",
                (ORG, ITEM),
                "GET",
                f"/organizations/{ORG}/contacts/{ITEM}",
                None,
            ),
            (
                "update_organization_contact",
                (ORG, ITEM, PAYLOAD),
                "PUT",
                f"/organizations/{ORG}/contacts/{ITEM}",
                PAYLOAD,
            ),
            (
                "delete_organization_contact",
                (ORG, ITEM),
                "DELETE",
                f"/organizations/{ORG}/contacts/{ITEM}",
                None,
            ),
            (
                "get_organization_role",
                (ORG, ITEM),
                "GET",
                f"/organizations/{ORG}/roles/{ITEM}",
                None,
            ),
            (
                "update_organization_role",
                (ORG, ITEM, PAYLOAD),
                "PUT",
                f"/organizations/{ORG}/roles/{ITEM}",
                PAYLOAD,
            ),
            (
                "delete_organization_role",
                (ORG, ITEM),
                "DELETE",
                f"/organizations/{ORG}/roles/{ITEM}",
                None,
            ),
        ]
        for name, args, method, path, body in cases:
            with self.subTest(operation=name):
                self.assert_json_route(name, args, method, path, body=body)

    def test_questionnaire_routes(self):
        base = f"/organizations/{ORG}/questionnaires/{ITEM}"
        cases = [
            (
                "create_questionnaire",
                (ORG, PAYLOAD),
                "POST",
                f"/organizations/{ORG}/questionnaires",
                PAYLOAD,
            ),
            ("get_questionnaire", (ORG, ITEM), "GET", base, None),
            ("update_questionnaire", (ORG, ITEM, PAYLOAD), "PUT", base, PAYLOAD),
            ("publish_questionnaire", (ORG, ITEM), "POST", base + "/publish", None),
            (
                "send_questionnaire",
                (ORG, ITEM, PAYLOAD),
                "POST",
                base + "/send",
                PAYLOAD,
            ),
            (
                "update_questionnaire_status",
                (ORG, ITEM, PAYLOAD),
                "POST",
                base + "/status",
                PAYLOAD,
            ),
            (
                "get_questionnaire_element",
                (ORG, ITEM, OTHER),
                "GET",
                base + f"/elements/{OTHER}",
                None,
            ),
            (
                "update_questionnaire_element",
                (ORG, ITEM, OTHER, PAYLOAD),
                "PUT",
                base + f"/elements/{OTHER}",
                PAYLOAD,
            ),
            (
                "delete_questionnaire_element",
                (ORG, ITEM, OTHER),
                "DELETE",
                base + f"/elements/{OTHER}",
                None,
            ),
            (
                "create_questionnaire_schedule",
                (ORG, ITEM, PAYLOAD),
                "POST",
                base + "/schedules",
                PAYLOAD,
            ),
            (
                "get_questionnaire_schedule",
                (ORG, ITEM, OTHER),
                "GET",
                base + f"/schedules/{OTHER}",
                None,
            ),
            (
                "update_questionnaire_schedule",
                (ORG, ITEM, OTHER, PAYLOAD),
                "PUT",
                base + f"/schedules/{OTHER}",
                PAYLOAD,
            ),
            (
                "delete_questionnaire_schedule",
                (ORG, ITEM, OTHER),
                "DELETE",
                base + f"/schedules/{OTHER}",
                None,
            ),
            (
                "get_questionnaire_version",
                (ORG, ITEM, 2),
                "GET",
                base + "/versions/2",
                None,
            ),
            (
                "clone_questionnaire",
                (ORG, ITEM, 2),
                "POST",
                base + "/versions/2/clone",
                None,
            ),
        ]
        for name, args, method, path, body in cases:
            with self.subTest(operation=name):
                self.assert_json_route(name, args, method, path, body=body)

    def test_assessment_routes(self):
        base = f"/organizations/{ORG}/assessments/{ITEM}"
        cases = [
            ("get_assessment", (ORG, ITEM), "GET", base, None),
            (
                "update_assessment_status",
                (ORG, ITEM, PAYLOAD),
                "POST",
                base + "/status",
                PAYLOAD,
            ),
            ("get_assessment_history", (ORG, ITEM), "GET", base + "/history", None),
            (
                "get_assessment_question_history",
                (ORG, ITEM),
                "GET",
                base + "/history/questions",
                None,
            ),
            (
                "get_assessment_element",
                (ORG, ITEM, OTHER),
                "GET",
                base + f"/elements/{OTHER}",
                None,
            ),
            (
                "get_assessment_question",
                (ORG, ITEM, OTHER),
                "GET",
                base + f"/questions/{OTHER}",
                None,
            ),
            (
                "create_assessment_answer",
                (ORG, ITEM, OTHER, PAYLOAD),
                "POST",
                base + f"/questions/{OTHER}/answers",
                PAYLOAD,
            ),
            (
                "update_assessment_answer_status",
                (ORG, ITEM, OTHER, PAYLOAD),
                "POST",
                base + f"/questions/{OTHER}/answers/status",
                PAYLOAD,
            ),
            (
                "create_assessment_question_comment",
                (ORG, ITEM, OTHER, PAYLOAD),
                "POST",
                base + f"/questions/{OTHER}/comments",
                PAYLOAD,
            ),
            (
                "create_assessment_comment",
                (ORG, ITEM, PAYLOAD),
                "POST",
                base + "/comments",
                PAYLOAD,
            ),
            (
                "get_assessment_dashboard",
                (ORG, PAYLOAD),
                "POST",
                f"/organizations/{ORG}/summary/assessments",
                PAYLOAD,
            ),
        ]
        for name, args, method, path, body in cases:
            with self.subTest(operation=name):
                self.assert_json_route(name, args, method, path, body=body)

    def test_webhook_routes(self):
        base = f"/organizations/{ORG}/webhooks/{ITEM}"
        cases = [
            (
                "create_organization_webhook",
                (ORG, PAYLOAD),
                "POST",
                f"/organizations/{ORG}/webhooks",
                PAYLOAD,
            ),
            ("get_organization_webhook", (ORG, ITEM), "GET", base, None),
            ("update_organization_webhook", (ORG, ITEM, PAYLOAD), "PUT", base, PAYLOAD),
            ("delete_organization_webhook", (ORG, ITEM), "DELETE", base, None),
            (
                "get_organization_webhook_metrics",
                (ORG, ITEM),
                "POST",
                base + "/metrics",
                None,
            ),
        ]
        for name, args, method, path, body in cases:
            with self.subTest(operation=name):
                self.assert_json_route(name, args, method, path, body=body)

    def test_summary_routes(self):
        base = f"/organizations/{ORG}"
        cases = [
            ("get_alert_summary", base + "/summaries/alerts"),
            ("get_compliance_detail_summary", base + "/summaries/compliances/details"),
            (
                "get_compliance_overtime_summary",
                base + "/summaries/compliances/overtime",
            ),
            (
                "get_scan_target_overtime_summary",
                base + "/summaries/scantargets/overtime",
            ),
            ("get_score_detail_summary", base + "/summaries/scores/details"),
            ("get_score_overtime_summary", base + "/summaries/scores/overtime"),
            (
                "get_following_compliance_detail_summary",
                base + "/followings/summaries/compliances/details",
            ),
            (
                "get_following_compliance_overtime_summary",
                base + "/followings/summaries/compliances/overtime",
            ),
            (
                "get_following_scan_target_overtime_summary",
                base + "/followings/summaries/scantargets/overtime",
            ),
            (
                "get_following_score_detail_summary",
                base + "/followings/summaries/scores/details",
            ),
            (
                "get_following_score_overtime_summary",
                base + "/followings/summaries/scores/overtime",
            ),
            (
                "get_follower_scan_target_detail_summary",
                base + "/followers/summaries/scantargets/details",
            ),
            (
                "get_follower_scan_target_overtime_summary",
                base + "/followers/summaries/scantargets/overtime",
            ),
        ]
        for name, path in cases:
            with self.subTest(operation=name):
                self.assert_json_route(name, (ORG,), "POST", path, body={})
        self.assert_json_route(
            "get_global_alert_score_summary",
            (PAYLOAD,),
            "POST",
            "/summaries/alerts/scores",
            body=PAYLOAD,
        )

    def test_paginated_iterators_follow_documented_routes(self):
        questionnaire = f"/organizations/{ORG}/questionnaires/{ITEM}"
        assessment = f"/organizations/{ORG}/assessments/{ITEM}"
        cases = [
            ("iter_documents", (), "GET", "/me/documents", None),
            (
                "iter_organization_events",
                (ORG,),
                "GET",
                f"/organizations/{ORG}/events",
                None,
            ),
            (
                "iter_organization_contacts",
                (ORG,),
                "GET",
                f"/organizations/{ORG}/contacts",
                None,
            ),
            (
                "iter_organization_roles",
                (ORG,),
                "GET",
                f"/organizations/{ORG}/roles",
                None,
            ),
            (
                "iter_questionnaires",
                (ORG,),
                "GET",
                f"/organizations/{ORG}/questionnaires",
                None,
            ),
            (
                "iter_questionnaire_elements",
                (ORG, ITEM),
                "GET",
                questionnaire + "/elements",
                None,
            ),
            (
                "iter_questionnaire_schedules",
                (ORG, ITEM),
                "GET",
                questionnaire + "/schedules",
                None,
            ),
            (
                "iter_questionnaire_versions",
                (ORG, ITEM),
                "GET",
                questionnaire + "/versions",
                None,
            ),
            (
                "iter_questionnaire_version_elements",
                (ORG, ITEM, 2),
                "GET",
                questionnaire + "/versions/2/elements",
                None,
            ),
            (
                "iter_assessments",
                (ORG,),
                "POST",
                f"/organizations/{ORG}/assessments",
                {},
            ),
            (
                "iter_assessment_elements",
                (ORG, ITEM),
                "GET",
                assessment + "/elements",
                None,
            ),
            (
                "iter_assessment_questions",
                (ORG, ITEM),
                "GET",
                assessment + "/questions",
                None,
            ),
            (
                "iter_assessment_question_comments",
                (ORG, ITEM, OTHER),
                "GET",
                assessment + f"/questions/{OTHER}/comments",
                None,
            ),
            (
                "iter_assessment_comments",
                (ORG, ITEM),
                "GET",
                assessment + "/comments",
                None,
            ),
            (
                "iter_organization_webhooks",
                (ORG,),
                "GET",
                f"/organizations/{ORG}/webhooks",
                None,
            ),
            (
                "iter_grouped_follower_alerts",
                (ORG,),
                "POST",
                f"/organizations/{ORG}/followers/alerts/rules",
                {},
            ),
        ]
        for name, args, method, path, body in cases:
            with self.subTest(operation=name):
                self.response.json.return_value = {"data": [{"id": ITEM}]}
                self.assertEqual(
                    list(getattr(self.client, name)(*args)), [{"id": ITEM}]
                )
                self.client._request.assert_called_once_with(
                    method, path, params={"size": 1000}, body=body
                )
                self.client._request.reset_mock()

    def test_questionnaire_filters_and_cursor_are_encoded_as_query_parameters(self):
        result = self.client._get_questionnaires_page(
            ORG,
            order="name",
            sort=zanshinsdk.SortOrder.DESC,
            name="Risk review",
            status="ACTIVE",
            cursor="next",
            size=25,
        )
        self.assertEqual(result, {"id": ITEM})
        self.client._request.assert_called_once_with(
            "GET",
            f"/organizations/{ORG}/questionnaires",
            params={
                "order": "name",
                "sort": "DESC",
                "name": "Risk review",
                "status": "ACTIVE",
                "cursor": "next",
                "size": 25,
            },
            body=None,
        )

    def test_document_download_returns_the_unparsed_response(self):
        result = self.client.download_document(ITEM)
        self.assertIs(result, self.response)
        self.response.json.assert_not_called()
        self.client._request.assert_called_once_with(
            "GET", f"/me/documents/{ITEM}/download"
        )

    def test_missing_body_is_rejected_before_a_required_post(self):
        with self.assertRaisesRegex(ValueError, "required body"):
            self.client.create_attachment(None)
        self.client._request.assert_not_called()
