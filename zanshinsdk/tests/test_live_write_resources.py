"""Opt-in live tests that only modify resources created by the test."""

import os
import unittest
from uuid import UUID, uuid4

import httpx

from zanshinsdk import Client


@unittest.skipUnless(
    os.getenv("ZANSHIN_LIVE_WRITE_TESTS") == "1"
    and os.getenv("ZANSHIN_API_KEY")
    and os.getenv("ZANSHIN_API_URL")
    and os.getenv("ZANSHIN_LIVE_ORGANIZATION_ID"),
    "Live write tests require explicit opt-in, API URL, key, and organization ID",
)
class TestLiveWriteResources(unittest.TestCase):
    def setUp(self):
        self.organization_id = str(UUID(os.environ["ZANSHIN_LIVE_ORGANIZATION_ID"]))
        self.client = Client(
            profile=None,
            api_key=os.environ["ZANSHIN_API_KEY"],
            api_url=os.environ["ZANSHIN_API_URL"],
        )
        self.addCleanup(self.client.close)
        self.marker = f"sdk-test-{uuid4().hex[:16]}"

    def _exercise(self, create, get, update, delete, iterate, body):
        original_name = self.marker
        updated_name = f"{self.marker}-updated"
        known_ids = set()
        uncertain_create = False

        def find_resources():
            return [
                item
                for item in iterate(self.organization_id)
                if item.get("name") in (original_name, updated_name)
            ]

        def cleanup():
            candidates = []
            deleted = set()
            try:
                candidates = find_resources()
            finally:
                for resource_id in known_ids:
                    self.assertIs(delete(self.organization_id, resource_id), True)
                    deleted.add(resource_id)
            for item in candidates:
                resource_id = str(UUID(item["id"]))
                if resource_id not in deleted:
                    self.assertIs(delete(self.organization_id, resource_id), True)
            self.assertFalse(
                find_resources(), "Temporary resources remain after cleanup"
            )
            self.assertFalse(
                uncertain_create and not known_ids and not candidates,
                f"Creation outcome uncertain; check for resource named {original_name}",
            )

        self.assertFalse(find_resources(), "Generated resource name already exists")
        self.addCleanup(cleanup)
        uncertain_create = True
        try:
            created = create(self.organization_id, body)
        except httpx.HTTPStatusError as exc:
            uncertain_create = exc.response.status_code >= 500
            raise
        self.assertIsInstance(created, dict)
        resource_id = str(UUID(created["id"]))
        known_ids.add(resource_id)
        uncertain_create = False
        self.assertEqual(created["name"], original_name)
        self.assertEqual(get(self.organization_id, resource_id)["name"], original_name)
        updated = update(self.organization_id, resource_id, {"name": updated_name})
        self.assertEqual(updated["id"], resource_id)
        self.assertEqual(get(self.organization_id, resource_id)["name"], updated_name)

    def test_contact_lifecycle(self):
        self._exercise(
            self.client.create_organization_contact,
            self.client.get_organization_contact,
            self.client.update_organization_contact,
            self.client.delete_organization_contact,
            self.client.iter_organization_contacts,
            {
                "name": self.marker,
                "email": f"{self.marker}@example.invalid",
                "primary": False,
            },
        )

    def test_role_lifecycle(self):
        permissions = (
            "organizationSettings",
            "organizationMembers",
            "organizationAlerts",
            "organizationScanTargets",
            "followingAlerts",
            "followingQuestionnaires",
            "followingAssessments",
            "followingOrganizations",
            "followerAssessments",
            "followerOrganizations",
        )
        self._exercise(
            self.client.create_organization_role,
            self.client.get_organization_role,
            self.client.update_organization_role,
            self.client.delete_organization_role,
            self.client.iter_organization_roles,
            {
                "name": self.marker,
                "description": "Temporary SDK live test",
                "maskOrganizationAlerts": False,
                **{permission: "NO_ACCESS" for permission in permissions},
            },
        )

    def test_webhook_lifecycle(self):
        synthetic_event = (
            "SdkTest"
            + uuid4().hex.translate(str.maketrans("0123456789", "ghijklmnop"))
            + "Created"
        )
        event_names = self.client.get_event_names()
        self.assertIsInstance(event_names, dict)
        for names in event_names.values():
            self.assertIsInstance(names, list)
            self.assertNotIn(synthetic_event, names)
        self._exercise(
            self.client.create_organization_webhook,
            self.client.get_organization_webhook,
            self.client.update_organization_webhook,
            self.client.delete_organization_webhook,
            self.client.iter_organization_webhooks,
            {
                "name": self.marker,
                "description": "Temporary SDK live test",
                "url": "https://sdk-test.example.invalid/",
                "events": [synthetic_event],
                "authorization": {"type": "NONE"},
            },
        )


class TestLiveWriteCleanup(unittest.TestCase):
    def setUp(self):
        self.case = TestLiveWriteResources("test_contact_lifecycle")
        self.case.organization_id = "11111111-1111-4111-8111-111111111111"
        self.case.marker = "sdk-test-fixture"
        self.resource_id = "22222222-2222-4222-8222-222222222222"
        self.resources = {}

    def create(self, organization_id, body):
        item = {"id": self.resource_id, **body}
        self.resources[self.resource_id] = item
        return item.copy()

    def get(self, organization_id, resource_id):
        return self.resources[resource_id].copy()

    def update(self, organization_id, resource_id, body):
        self.resources[resource_id].update(body)
        return self.resources[resource_id].copy()

    def delete(self, organization_id, resource_id):
        del self.resources[resource_id]
        return True

    def iterate(self, organization_id):
        return iter(list(self.resources.values()))

    def test_cleanup_removes_created_resource_after_update_failure(self):
        other_id = "33333333-3333-4333-8333-333333333333"
        self.resources[other_id] = {"id": other_id, "name": "unrelated"}

        def fail_update(*args):
            raise RuntimeError("update failed")

        with self.assertRaises(RuntimeError):
            self.case._exercise(
                self.create,
                self.get,
                fail_update,
                self.delete,
                self.iterate,
                {"name": self.case.marker},
            )
        self.assertTrue(self.case.doCleanups())
        self.assertEqual(
            self.resources, {other_id: {"id": other_id, "name": "unrelated"}}
        )

    def test_cleanup_reconciles_creation_with_lost_response(self):
        def fail_after_create(organization_id, body):
            self.create(organization_id, body)
            raise httpx.ReadTimeout("response lost")

        with self.assertRaises(httpx.ReadTimeout):
            self.case._exercise(
                fail_after_create,
                self.get,
                self.update,
                self.delete,
                self.iterate,
                {"name": self.case.marker},
            )
        self.assertTrue(self.case.doCleanups())
        self.assertEqual(self.resources, {})

    def test_unresolved_creation_is_reported(self):
        def lose_response(organization_id, body):
            raise httpx.ReadTimeout("response lost")

        with self.assertRaises(httpx.ReadTimeout):
            self.case._exercise(
                lose_response,
                self.get,
                self.update,
                self.delete,
                self.iterate,
                {"name": self.case.marker},
            )
        self.assertFalse(self.case.doCleanups())
