import httpx
import pytest

import src.app as app_module


pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def activities(monkeypatch):
    test_activities = {
        "Chess Club": {"participants": ["first@example.edu", "second@example.edu"]},
        "Art Club": {"participants": ["first@example.edu"]},
    }
    monkeypatch.setattr(app_module, "activities", test_activities)
    return test_activities


@pytest.fixture
async def client(activities):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app_module.app), base_url="http://test"
    ) as client:
        yield client


async def test_unregister_removes_only_the_selected_participant_and_activity(
    client, activities
):
    # Arrange
    email = "first@example.edu"

    # Act
    response = await client.delete(
        "/activities/Chess%20Club/signup", params={"email": email}
    )
    activities_response = await client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert activities["Chess Club"]["participants"] == ["second@example.edu"]
    assert activities["Art Club"]["participants"] == [email]
    assert activities_response.json()["Chess Club"]["participants"] == ["second@example.edu"]


@pytest.mark.parametrize(
    ("activity", "email", "detail"),
    [
        ("Missing", "first@example.edu", "Activity not found"),
        ("Chess Club", "missing@example.edu", "Student is not signed up for this activity"),
    ],
)
async def test_unregister_missing_activity_or_participant(
    client, activities, activity, email, detail
):
    # Arrange
    original_participants = ["first@example.edu", "second@example.edu"]

    # Act
    response = await client.delete(
        f"/activities/{activity}/signup", params={"email": email}
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == detail
    assert activities["Chess Club"]["participants"] == original_participants
