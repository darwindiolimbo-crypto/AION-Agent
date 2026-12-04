import unittest

from scripts.send_music_rights_inquiries import validate_request


class MusicRightsOutreachValidationTests(unittest.TestCase):
    def setUp(self):
        self.request = {
            "track_title": "Example Song",
            "artist": "Example Artist",
            "rights_scope": "both",
            "recipient_name": "Licensing Team",
            "to": "licensing@example.org",
            "official_source_url": "https://example.org",
            "contact_source_url": "https://example.org/contact",
            "contact_method": "public_business_email",
            "evidence_excerpt": "Official licensing contact page lists this address.",
            "subject": "Permission request — Example Song",
            "body": (
                "This is a non-binding, negotiable request for written permission "
                "to make a lyric video for Example Song by Example Artist. "
                "We propose a negotiable shared revenue arrangement. Please clarify "
                "Content ID handling and provide written permission."
            ),
            "owner_authorized": True,
            "status": "ready_to_send",
        }

    def test_accepts_complete_owner_authorized_nonbinding_request(self):
        self.assertIsNone(validate_request(self.request))

    def test_rejects_request_without_owner_authorization(self):
        self.request["owner_authorized"] = False
        self.assertIn("owner-authorized", validate_request(self.request))

    def test_rejects_unapproved_queue_state(self):
        self.request["status"] = "pending_approval"
        self.assertIn("ready_to_send", validate_request(self.request))

    def test_rejects_invalid_rights_scope(self):
        self.request["rights_scope"] = "all_rights"
        self.assertIn("rights_scope", validate_request(self.request))

    def test_rejects_missing_shared_monetization_terms(self):
        self.request["body"] = "Please grant permission for this song."
        self.assertIn("missing required", validate_request(self.request))


if __name__ == "__main__":
    unittest.main()
