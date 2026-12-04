import unittest
from unittest.mock import patch

import httpx

from src.app import activities, app


class UnregisterTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.activities_patch = patch.dict(
            activities,
            {
                "Chess Club": {"participants": ["first@example.edu", "second@example.edu"]},
                "Art Club": {"participants": ["first@example.edu"]},
            },
            clear=True,
        )
        self.activities_patch.start()
        self.addCleanup(self.activities_patch.stop)
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        )
        self.addAsyncCleanup(self.client.aclose)

    async def test_unregister_removes_only_the_selected_participant_and_activity(self):
        response = await self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": "first@example.edu"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(activities["Chess Club"]["participants"], ["second@example.edu"])
        self.assertEqual(activities["Art Club"]["participants"], ["first@example.edu"])
        self.assertEqual((await self.client.get("/activities")).json()["Chess Club"]["participants"], ["second@example.edu"])

    async def test_unregister_missing_activity_or_participant(self):
        for activity, email, detail in (
            ("Missing", "first@example.edu", "Activity not found"),
            ("Chess Club", "missing@example.edu", "Student is not signed up for this activity"),
        ):
            with self.subTest(activity=activity, email=email):
                response = await self.client.delete(
                    f"/activities/{activity}/signup", params={"email": email}
                )
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["detail"], detail)
        self.assertEqual(activities["Chess Club"]["participants"], ["first@example.edu", "second@example.edu"])
