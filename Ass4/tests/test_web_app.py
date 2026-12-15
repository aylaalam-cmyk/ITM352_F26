import sys
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import web_app as game


class IdolMatchingTests(unittest.TestCase):
    def setUp(self):
        game.SCRAPE_CACHE.clear()
        game.app.config["TESTING"] = True

    def test_scrapes_multiple_mbti_types_and_caches_profiles(self):
        profile_page = b"""
            <p><strong>Stage Name:</strong> Martin (Korean name)<br>
            <strong>Birth Name:</strong> Martin Edwards<br>
            <strong>MBTI Type:</strong> INFP/ENFP</p>
        """
        with patch.object(
            game,
            "urlopen",
            return_value=BytesIO(profile_page),
        ) as fetch:
            idols = game.scrape_group_idols(
                "CORTIS",
                game.KPROFILES_SOURCES["CORTIS"],
            )
            cached_idols = game.scrape_group_idols(
                "CORTIS",
                game.KPROFILES_SOURCES["CORTIS"],
            )

        self.assertEqual(idols[0]["name"], "Martin")
        self.assertEqual(idols[0]["types"], ["INFP", "ENFP"])
        self.assertEqual(cached_idols, idols)
        fetch.assert_called_once()

    def test_scores_exact_and_closest_matches(self):
        idols = [
            {"id": "CORTIS:Martin", "group": "CORTIS", "name": "Martin", "types": ["ENFP"]},
            {"id": "BTS:Jin", "group": "BTS", "name": "Jin", "types": ["INTP"]},
        ]

        scored_idols, best_distance = game.score_idols("ENFP", idols)
        self.assertEqual(best_distance, 0)
        self.assertEqual(
            [idol["name"] for idol in scored_idols if idol["distance"] == 0],
            ["Martin"],
        )

        scored_idols, best_distance = game.score_idols("ISTJ", idols)
        self.assertEqual(best_distance, 2)
        self.assertEqual(
            [idol["name"] for idol in scored_idols if idol["distance"] == best_distance],
            ["Jin"],
        )

    def test_results_dropdown_can_select_another_member(self):
        idols_by_group = {
            "CORTIS": [
                {"id": "CORTIS:Martin", "group": "CORTIS", "name": "Martin", "types": ["ENFP"]},
            ],
            "ILLIT": [
                {"id": "ILLIT:Yunah", "group": "ILLIT", "name": "Yunah", "types": ["ENFP"]},
            ],
            "BTS": [
                {"id": "BTS:Jin", "group": "BTS", "name": "Jin", "types": ["INTP"]},
            ],
        }
        user_mbti = {
            "EI": {"E": 1, "I": 0},
            "SN": {"S": 0, "N": 1},
            "TF": {"T": 0, "F": 1},
            "JP": {"J": 0, "P": 1},
        }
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
            self.assertIn(b'name="idol"', response.data)
            self.assertIn(b'onchange="this.form.submit()"', response.data)
            self.assertIn(b'target="_blank"', response.data)
            self.assertNotIn(b'type="file"', response.data)

            selected_response = client.get(
                "/results",
                query_string={"idol": "ILLIT:Yunah"},
            )
            self.assertEqual(selected_response.status_code, 200)
            self.assertIn(b"Yunah from ILLIT", selected_response.data)
            self.assertEqual(
                client.get("/results?idol=not-a-member").status_code,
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

    def test_signed_in_user_can_retake_test_or_play_an_idol(self):
        idols_by_group = {
            "CORTIS": [
                {"id": "CORTIS:Martin", "group": "CORTIS", "name": "Martin", "types": ["ENFP"]},
            ],
            "ILLIT": [
                {"id": "ILLIT:Yunah", "group": "ILLIT", "name": "Yunah", "types": ["ENFP"]},
            ],
            "BTS": [
                {"id": "BTS:Jin", "group": "BTS", "name": "Jin", "types": ["INTP"]},
            ],
        }
        user_mbti = {
            "EI": {"E": 1, "I": 0},
            "SN": {"S": 0, "N": 1},
            "TF": {"T": 0, "F": 1},
            "JP": {"J": 1, "P": 0},
        }
        client = game.app.test_client()

        with (
            patch.object(game, "load_all_user_mbti", return_value={"test-user": user_mbti}),
            patch.object(
                game,
                "scrape_group_idols",
                side_effect=lambda group, source_url: idols_by_group[group],
            ),
        ):
            with client.session_transaction() as browser_session:
                browser_session["username"] = "test-user"

            home_response = client.get("/")
            self.assertIn(b"Retake the MBTI test", home_response.data)
            self.assertIn(b'href="/play"', home_response.data)

            play_response = client.get("/play")
            self.assertEqual(play_response.status_code, 200)
            self.assertIn(b"Your closest idol match is Martin", play_response.data)
            self.assertIn(b"BTS \xe2\x80\x94 Jin", play_response.data)
            self.assertIn(b'target="_blank"', play_response.data)

            selected_game = client.get(
                "/game",
                query_string={"idol": "ILLIT:Yunah"},
            )
            self.assertEqual(selected_game.status_code, 200)
            self.assertIn(b'href="/play"', selected_game.data)
            self.assertIn(b"Choose a different idol", selected_game.data)
            selected_image = client.get(
                "/game/player-photo",
                query_string={"idol": "ILLIT:Yunah"},
            )
            self.assertEqual(selected_image.status_code, 200)
            selected_image.close()

            with patch.object(game, "load_all_user_mbti", return_value={}):
                first_time_play = client.get("/play")
            self.assertEqual(first_time_play.status_code, 200)
            self.assertIn(b"Choose any idol to play", first_time_play.data)

    def test_named_default_images_are_selected_for_each_idol(self):
        image_contents = {
            "BTS:Jin": b"jin character",
            "BTS:J-Hope": b"j-hope character",
        }
        image_filenames = {
            "BTS:Jin": "jin.BTS.png",
            "BTS:J-Hope": "jhope.BTS.png",
        }
        client = game.app.test_client()

        with TemporaryDirectory() as temporary_directory:
            image_directory = Path(temporary_directory) / "idol_photos"
            (image_directory / "png").mkdir(parents=True)
            for idol_id, filename in image_filenames.items():
                (image_directory / "png" / filename).write_bytes(
                    image_contents[idol_id],
                )

            with patch.object(game, "DEFAULT_IDOL_IMAGE_DIR", image_directory):
                with client.session_transaction() as browser_session:
                    browser_session["username"] = "default-image-user"
                    browser_session["quiz_finished"] = True

                for idol_id, expected_contents in image_contents.items():
                    game_page = client.get(
                        "/game",
                        query_string={"idol": idol_id},
                    )
                    self.assertEqual(game_page.status_code, 200)
                    with game.app.test_request_context():
                        expected_image_url = game.url_for(
                            "game_player_photo",
                            idol=idol_id,
                        )
                    self.assertIn(expected_image_url.encode(), game_page.data)

                    response = client.get(
                        "/game/player-photo",
                        query_string={"idol": idol_id},
                    )
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.data, expected_contents)
                    response.close()

                self.assertEqual(client.post("/idol-image/upload").status_code, 404)

    def test_existing_idol_pngs_match_every_mbti_option(self):
        idol_ids = [
            "CORTIS:James",
            "CORTIS:Juhoon",
            "CORTIS:Martin",
            "CORTIS:Seonghyeon",
            "CORTIS:Keonho",
            "ILLIT:Yunah",
            "ILLIT:Wonhee",
            "ILLIT:Moka",
            "ILLIT:Minju",
            "ILLIT:Iroha",
            "BTS:V",
            "BTS:Suga",
            "BTS:RM",
            "BTS:Jungkook",
            "BTS:Jin",
            "BTS:Jimin",
            "BTS:J-Hope",
        ]

        for idol_id in idol_ids:
            with self.subTest(idol=idol_id):
                image_path = game.get_default_idol_image_path(idol_id)
                self.assertIsNotNone(image_path)
                self.assertTrue(image_path.is_file(), f"Missing PNG for {idol_id}")


if __name__ == "__main__":
    unittest.main()
