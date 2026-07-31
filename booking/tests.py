from unittest.mock import Mock, patch

from django.contrib.auth.models import User
from django.test import TestCase


class BookingFlowTests(TestCase):
    def test_booking_page_is_accessible_for_authenticated_users(self):
        user = User.objects.create_user(
            username="booker",
            email="booker@example.com",
            password="secret123",
        )
        self.client.force_login(user)

        response = self.client.get("/booking/")

        self.assertEqual(response.status_code, 200)

    def test_protected_pages_redirect_to_login(self):
        response = self.client.get("/dashboard/", follow=False)

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, "/?next=/dashboard/", fetch_redirect_response=False)


class RegistrationTests(TestCase):
    def test_registration_accepts_missing_profile_picture(self):
        response = self.client.post(
            "/register/",
            {
                "full_name": "New User",
                "age": "25",
                "gender": "Male",
                "email": "newuser@example.com",
                "password": "StrongPass123!",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email="newuser@example.com").exists())


class CalendarEventTests(TestCase):
    @patch("booking.services.requests.get")
    def test_calendar_events_endpoint_returns_fullcalendar_event_objects(self, mock_get):
        user = User.objects.create_user(
            username="calendaruser",
            email="calendar@example.com",
            password="secret123",
        )
        self.client.force_login(user)

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "response": {
                "holidays": [
                    {
                        "name": "Test Holiday",
                        "date": {"iso": "2026-07-01"},
                    }
                ]
            }
        }
        mock_get.return_value = mock_response

        response = self.client.get("/booking/calendar/", {"year": "2026", "month": "7"})

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertTrue(data)

        event = data[0]
        self.assertEqual(event["title"], "Test Holiday")
        self.assertEqual(event["start"], "2026-07-01")
        self.assertTrue(event["allDay"])
        self.assertEqual(event["classNames"], ["holiday"])
