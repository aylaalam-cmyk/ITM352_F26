import sys
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import web_app as game


class IdolMatchingTests(unittest.TestCase):
    def setUp(self):
        game.SCRAPE_CACHE.clear()

    def test_scrapes_stage_names_and_multiple_mbti_types(self):
        profile_page = b"""
            <p><strong>Stage Name:</strong> Martin (Korean name)<br>
            <strong>Birth Name:</strong> Martin Edwards<br>
            <strong>MBTI Type:</strong> INFP/ENFP</p>
            <p><strong>Stage Name:</strong> RM (Korean name) [formerly Rap Monster]<br>
            <strong>Birth Name:</strong> Kim Namjoon<br>
            <strong>MBTI Type:</strong> ENTP</p>
        """
        with patch.object(
            game,
            "urlopen",
            return_value=BytesIO(profile_page),
        ) as fetch:
            idols = game.scrape_group_idols("CORTIS", game.KPROFILES_SOURCES["CORTIS"])
            cached_idols = game.scrape_group_idols(
                "CORTIS",
                game.KPROFILES_SOURCES["CORTIS"],
            )

        self.assertEqual(len(idols), 2)
        self.assertEqual(cached_idols, idols)
        fetch.assert_called_once()
        self.assertEqual(idols[0]["name"], "Martin")
        self.assertEqual(idols[0]["types"], ["INFP", "ENFP"])
        self.assertEqual(idols[1]["name"], "RM")
        self.assertEqual(idols[1]["types"], ["ENTP"])

    def test_returns_exact_matches_or_all_nearest_matches(self):
        idols = [
            {
                "id": "CORTIS:Martin",
                "group": "CORTIS",
                "name": "Martin",
                "types": ["INFP", "ENFP"],
            },
            {
                "id": "ILLIT:Yunah",
                "group": "ILLIT",
                "name": "Yunah",
                "types": ["ENFP"],
            },
            {
                "id": "BTS:Jin",
                "group": "BTS",
                "name": "Jin",
                "types": ["INTP"],
            },
        ]

        scored_idols, best_distance = game.score_idols("ENFP", idols)
        exact_matches = [idol for idol in scored_idols if idol["distance"] == 0]
        self.assertEqual(best_distance, 0)
        self.assertEqual(
            {idol["name"] for idol in exact_matches},
            {"Martin", "Yunah"},
        )

        scored_idols, best_distance = game.score_idols("ISTJ", idols)
        nearest_matches = [
            idol for idol in scored_idols if idol["distance"] == best_distance
        ]
        self.assertEqual(
            {idol["name"] for idol in nearest_matches},
            {"Jin"},
        )
        self.assertEqual(best_distance, 2)
        self.assertEqual(nearest_matches[0]["distance"], 2)

    def test_results_dropdown_can_select_any_scraped_idol(self):
        idols_by_group = {
            "CORTIS": [
                {
                    "id": "CORTIS:Martin",
                    "group": "CORTIS",
                    "name": "Martin",
                    "types": ["ENFP"],
                },
            ],
            "ILLIT": [
                {
                    "id": "ILLIT:Yunah",
                    "group": "ILLIT",
                    "name": "Yunah",
                    "types": ["ENFP"],
                },
            ],
            "BTS": [
                {
                    "id": "BTS:Jin",
                    "group": "BTS",
                    "name": "Jin",
                    "types": ["INTP"],
                },
            ],
        }
        user_mbti = {
            "EI": {"E": 1, "I": 0},
            "SN": {"S": 0, "N": 1},
            "TF": {"T": 0, "F": 1},
            "JP": {"J": 0, "P": 1},
        }
        game.app.config["TESTING"] = True
        client = game.app.test_client()

        with (
            patch.object(game, "load_user_mbti", return_value=user_mbti),
            patch.object(
                game,
                "scrape_group_idols",
                side_effect=lambda group, source_url: idols_by_group[group],
            ),
        ):
            with client.session_transaction() as browser_session:
                browser_session["username"] = "test-user"
                browser_session["quiz_finished"] = True

            response = client.get("/results")
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'<select id="idol" name="idol">', response.data)

            selected_response = client.get(
                "/results",
                query_string={"idol": "ILLIT:Yunah"},
            )
            self.assertEqual(selected_response.status_code, 200)
            self.assertIn(b"Yunah from ILLIT", selected_response.data)
            self.assertEqual(
                client.get("/results?idol=BTS:Jin").status_code,
                200,
            )
            self.assertEqual(
                client.get("/results?idol=not-a-match").status_code,
                400,
            )
            with patch.object(
                game,
                "scrape_group_idols",
                side_effect=game.IdolScrapeError("KProfiles is unavailable."),
            ):
                failed_response = client.get("/results")
            self.assertEqual(failed_response.status_code, 503)
            self.assertIn(
                b"No idol MBTI profiles could be loaded",
                failed_response.data,
            )


if __name__ == "__main__":
    unittest.main()
