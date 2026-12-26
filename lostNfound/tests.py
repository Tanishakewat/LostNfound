from django.contrib.auth.hashers import identify_hasher
from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from .models import Claim, Item, Person
from .views import distance, similarity, straighten


class NLPTests(TestCase):
    def test_tfidf_similarity_handles_matches_and_empty_vocabulary(self):
        self.assertAlmostEqual(similarity("black samsung phone", "black samsung phone"), 1.0)
        self.assertGreater(similarity("black samsung phone", "black samsung"), 0.0)
        self.assertEqual(similarity("", ""), 0.0)
        self.assertEqual(similarity("a", "the"), 0.0)

    def test_location_distance_handles_empty_values(self):
        self.assertEqual(distance("", ""), 0)
        self.assertEqual(distance("", "campus"), 1)

    def test_keywords_are_normalized(self):
        self.assertEqual(straighten(" Key, phone,KEY "), "key,phone")


class LostNfoundWorkflowTests(TestCase):
    def setUp(self):
        self.owner = Person.objects.create(
            username="owner",
            name="Item Owner",
            password="legacy-password",
        )
        self.finder = Person.objects.create(
            username="finder",
            name="Finder",
            password="finder-password",
        )

    def test_home_and_forms_render_static_assets_and_reverse_links(self):
        response = self.client.get(reverse("lostNfound:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/static/lostNfound/style.css")
        self.assertContains(response, reverse("lostNfound:Registration"))
        self.assertEqual(self.client.get(reverse("lostNfound:Registration")).status_code, 200)
        self.assertEqual(self.client.get(reverse("lostNfound:Request")).status_code, 200)
        self.assertEqual(self.client.get(reverse("lostNfound:search")).status_code, 200)

    def test_registration_hashes_password_and_login_upgrades_legacy_password(self):
        response = self.client.post(
            reverse("lostNfound:Register"),
            {
                "username": "new-user",
                "name": "New User",
                "password": "a-strong-password",
                "password_conf": "a-strong-password",
            },
        )
        self.assertEqual(response.status_code, 200)
        registered = Person.objects.get(username="new-user")
        self.assertNotEqual(registered.password, "a-strong-password")
        identify_hasher(registered.password)
        self.assertTrue(registered.check_password("a-strong-password"))

        response = self.client.post(
            reverse("lostNfound:login"),
            {"username": self.owner.username, "password": "legacy-password"},
        )
        self.assertEqual(response.status_code, 200)
        self.owner.refresh_from_db()
        self.assertNotEqual(self.owner.password, "legacy-password")
        identify_hasher(self.owner.password)

    def test_item_claim_search_and_unlink_workflow(self):
        item = Item.objects.create(
            person=self.owner,
            name="phone",
            description="black samsung phone",
            keywords="black,phone",
            location="north campus",
        )
        response = self.client.post(
            reverse("lostNfound:make_claim", args=[item.pk]),
            {
                "username": self.finder.username,
                "password": self.finder.password,
                "make": "1",
                "description": "Black Samsung phone found",
                "keywords": "phone,black",
                "location": "north campus",
            },
        )
        self.assertEqual(response.status_code, 200)
        claim = Claim.objects.get(person=self.finder)
        self.assertTrue(item.claim_set.filter(pk=claim.pk).exists())
        self.assertEqual(self.client.get(reverse("lostNfound:item", args=[item.pk])).status_code, 200)
        self.assertEqual(
            self.client.get(reverse("lostNfound:see_claim", args=[item.pk, claim.pk])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse("lostNfound:see_Claim", args=[claim.pk])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse("lostNfound:file_report", args=[self.owner.pk])).status_code,
            200,
        )
        self.assertContains(
            self.client.get(reverse("lostNfound:item", args=[item.pk])),
            f"{settings.MEDIA_URL}default.png",
        )

        response = self.client.post(
            reverse("lostNfound:search_result"),
            {"items": "search", "description": "black samsung phone"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "phone")

        response = self.client.post(
            reverse("lostNfound:search_result"),
            {"claims": "search", "description": "Black Samsung phone found"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("lostNfound:see_Claim", args=[claim.pk]))

        response = self.client.post(
            reverse("lostNfound:dissolve_claim"),
            {
                "item_id": item.pk,
                "claim_id": claim.pk,
                "password": "legacy-password",
                "unlink": "1",
            },
        )
        self.assertContains(response, "done")
        self.assertFalse(item.claim_set.filter(pk=claim.pk).exists())

        response = self.client.post(
            reverse("lostNfound:make_Request"),
            {
                "username": self.finder.username,
                "password": "finder-password",
                "claim": "1",
                "name": "phone",
                "description": "A phone found near the library",
            },
        )
        self.assertEqual(response.status_code, 200)
        linked_claim = Claim.objects.get(
            person=self.finder,
            description="A phone found near the library",
        )
        response = self.client.post(
            reverse("lostNfound:make_claim", args=[item.pk]),
            {
                "username": self.finder.username,
                "password": "finder-password",
                "link": "1",
                "claim_id": linked_claim.pk,
            },
        )
        self.assertContains(response, "done")
        self.assertTrue(item.claim_set.filter(pk=linked_claim.pk).exists())

    def test_request_creation_and_dissolve_workflow(self):
        response = self.client.post(
            reverse("lostNfound:make_Request"),
            {
                "username": self.owner.username,
                "password": "legacy-password",
                "item": "1",
                "name": "wallet",
                "description": "brown leather wallet",
                "keywords": "wallet,brown",
                "location": "library",
            },
        )
        self.assertEqual(response.status_code, 200)
        item = Item.objects.get(name="wallet")
        self.assertEqual(item.person_id, self.owner.pk)

        response = self.client.post(
            reverse("lostNfound:dissolve_Request"),
            {"id": item.pk, "password": "legacy-password"},
        )
        self.assertContains(response, "done")
        self.assertFalse(Item.objects.filter(pk=item.pk).exists())

    def test_report_and_invalid_search_date(self):
        response = self.client.post(
            reverse("lostNfound:report"),
            {
                "criminal": self.owner.username,
                "reportee": self.finder.username,
                "password": self.finder.password,
                "description": "A test report",
                "make": "1",
            },
        )
        self.assertContains(response, "report has been made")
        self.assertEqual(self.finder.reports.count(), 1)
        self.assertNotContains(
            self.client.get(reverse("lostNfound:see_Person", args=[self.finder.pk])),
            "A test report",
        )
        self.assertContains(
            self.client.post(
                reverse("lostNfound:login"),
                {"username": self.finder.username, "password": "finder-password"},
            ),
            "A test report",
        )
        self.client.post(
            reverse("lostNfound:report"),
            {
                "criminal": self.owner.username,
                "reportee": self.finder.username,
                "password": "finder-password",
                "description": "A test report",
                "clear": "1",
            },
        )
        self.assertEqual(self.finder.reports.count(), 0)

        response = self.client.post(
            reverse("lostNfound:search_result"),
            {"items": "search", "date": "not-a-date"},
        )
        self.assertEqual(response.status_code, 400)
