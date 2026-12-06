from urllib.parse import unquote

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from .models import ClickScore

User = get_user_model()

PASSWORD = "StrongPass-123"


@pytest.fixture
def user(db):
    return User.objects.create_user(username="alice", password=PASSWORD)


@pytest.fixture
def auth_client(client, user):
    client.force_login(user)
    return client


def test_home_page_opens(client):
    response = client.get(reverse("home"))

    assert response.status_code == 200
    assert "Простой кликер" in response.content.decode()


def test_register_creates_user_and_score_and_logs_in(db, client):
    response = client.post(
        reverse("register"),
        {
            "username": "newbie",
            "password1": PASSWORD,
            "password2": PASSWORD,
        },
    )

    assert response.status_code == 302
    assert response.url == reverse("clicker")

    user = User.objects.get(username="newbie")
    assert user.click_score.score == 0
    assert client.session["_auth_user_id"] == str(user.pk)


def test_login_with_correct_password_redirects_to_clicker(client, user):
    response = client.post(
        reverse("login"),
        {"username": user.username, "password": PASSWORD},
    )

    assert response.status_code == 302
    assert response.url == reverse("clicker")
    assert client.session["_auth_user_id"] == str(user.pk)


def test_login_with_wrong_password_shows_error(client, user):
    response = client.post(
        reverse("login"),
        {"username": user.username, "password": "wrong-password"},
    )

    assert response.status_code == 200
    assert "Неверный логин или пароль." in response.content.decode()
    assert "_auth_user_id" not in client.session


def test_logout_redirects_home_and_clicker_requires_login(auth_client):
    assert auth_client.get(reverse("clicker")).status_code == 200

    response = auth_client.post(reverse("logout"))

    assert response.status_code == 302
    assert response.url == reverse("home")

    response = auth_client.get(reverse("clicker"))
    assert response.status_code == 302
    assert response.url.startswith(reverse("login"))


def test_clicker_requires_login(client):
    response = client.get(reverse("clicker"))

    assert response.status_code == 302
    assert response.url.startswith(reverse("login"))
    assert reverse("clicker") in unquote(response.url)


def test_clicker_shows_user_score(auth_client, user):
    ClickScore.objects.create(user=user, score=7)

    response = auth_client.get(reverse("clicker"))

    assert response.status_code == 200
    assert response.context["score"] == 7
    assert "7" in response.content.decode()


def test_click_increments_score_in_database(auth_client, user):
    score = ClickScore.objects.create(user=user)

    response = auth_client.post(reverse("clicker"))

    assert response.status_code == 302
    assert response.url == reverse("clicker")

    score.refresh_from_db()
    assert score.score == 1


def test_repeated_click_is_saved_again(auth_client, user):
    score = ClickScore.objects.create(user=user)

    auth_client.post(reverse("clicker"))
    score.refresh_from_db()
    assert score.score == 1

    auth_client.post(reverse("clicker"))
    score.refresh_from_db()
    assert score.score == 2


def test_click_does_not_change_other_users_score(client, user):
    other = User.objects.create_user(username="bob", password=PASSWORD)
    ClickScore.objects.create(user=user, score=3)
    other_score = ClickScore.objects.create(user=other, score=10)

    client.force_login(user)
    client.post(reverse("clicker"))

    assert ClickScore.objects.get(user=user).score == 4
    other_score.refresh_from_db()
    assert other_score.score == 10
