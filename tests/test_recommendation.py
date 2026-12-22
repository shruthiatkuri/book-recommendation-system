
from unittest.mock import patch


MODULE = "app.routers.recommendations"


def test_recommend_books_cache_hit(user_client):
    """Test recommendation response from cache."""

    cached_result = {
        "answer": "I recommend The Great Gatsby.",
        "sources": [
            {"id": 1, "title": "The Great Gatsby"}
        ]
    }

    with (
        patch(f"{MODULE}.get_conversation", return_value=[]),
        patch(f"{MODULE}.rewrite_contextual_query", return_value="recommend books"),
        patch(f"{MODULE}.get_cache", return_value=cached_result),
        patch(f"{MODULE}.save_message"),
        patch(f"{MODULE}.run_langchain_agent") as mock_agent,
        patch(f"{MODULE}.check_request_limit")
    ):

        response = user_client.post(
            "/recommend_books",
            json={
                "query": "Recommend books",
                "session_id": "test-session"
            }
        )

    assert response.status_code == 200
    assert "I recommend The Great Gatsby." in response.text
    assert '"type": "sources"' in response.text

    mock_agent.assert_not_called()


def test_recommend_books_cache_miss(user_client):
    """Test recommendation generation when cache is empty."""

    agent_events = [
        {"type": "token", "content": "I recommend "},
        {"type": "token", "content": "The Great Gatsby."},
        {"type": "sources", "data": [{"id": 1, "title": "The Great Gatsby"}]}
    ]

    with (
        patch(f"{MODULE}.get_conversation", return_value=[]),
        patch(f"{MODULE}.rewrite_contextual_query", return_value="recommend books"),
        patch(f"{MODULE}.get_cache", return_value=None),
        patch(f"{MODULE}.run_langchain_agent", return_value=iter(agent_events)),
        patch(f"{MODULE}.save_cache") as mock_save_cache,
        patch(f"{MODULE}.save_message"),
        patch(f"{MODULE}.check_request_limit")
    ):

        response = user_client.post(
            "/recommend_books",
            json={
                "query": "Recommend books",
                "session_id": "test-session"
            }
        )

    assert response.status_code == 200
    assert "I recommend " in response.text
    assert "The Great Gatsby." in response.text
    assert '"type": "sources"' in response.text

    mock_save_cache.assert_called_once()


def test_recommend_books_unauthorized(client):
    """Test recommendation endpoint without authentication."""

    response = client.post(
        "/recommend_books",
        json={
            "query": "Recommend books",
            "session_id": "test-session"
        }
    )

    assert response.status_code == 401
