import datetime
import json

import jwt
from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Profile


class JwtAuthTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="player@example.com",
            email="player@example.com",
            password="chess-pass-123",
        )
        Profile.objects.create(
            user=self.user,
            full_name="Player One",
            age=25,
            gender="Other",
        )

    def obtain_token(self):
        response = self.client.post(
            reverse("token_obtain"),
            data=json.dumps({
                "email": "player@example.com",
                "password": "chess-pass-123",
            }),
            content_type="application/json",
        )
        return response

    def test_obtain_token_with_valid_credentials(self):
        response = self.obtain_token()

        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.json())

    def test_obtain_token_with_invalid_credentials_is_rejected(self):
        response = self.client.post(
            reverse("token_obtain"),
            data=json.dumps({
                "email": "player@example.com",
                "password": "wrong-password",
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 401)

    def test_protected_endpoint_works_with_valid_token(self):
        token = self.obtain_token().json()["token"]

        response = self.client.get(
            reverse("jwt_me"),
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["email"], "player@example.com")
        self.assertEqual(data["full_name"], "Player One")

    def test_protected_endpoint_rejects_missing_token(self):
        response = self.client.get(reverse("jwt_me"))

        self.assertEqual(response.status_code, 401)

    def test_protected_endpoint_rejects_garbage_token(self):
        response = self.client.get(
            reverse("jwt_me"),
            HTTP_AUTHORIZATION="Bearer not-a-real-token",
        )

        self.assertEqual(response.status_code, 401)

    def test_protected_endpoint_rejects_expired_token(self):
        expired_payload = {
            "user_id": self.user.id,
            "email": self.user.email,
            "iat": datetime.datetime.utcnow() - datetime.timedelta(hours=2),
            "exp": datetime.datetime.utcnow() - datetime.timedelta(hours=1),
        }

        expired_token = jwt.encode(
            expired_payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )

        response = self.client.get(
            reverse("jwt_me"),
            HTTP_AUTHORIZATION=f"Bearer {expired_token}",
        )

        self.assertEqual(response.status_code, 401)
