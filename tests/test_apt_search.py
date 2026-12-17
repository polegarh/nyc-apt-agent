import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import apt_search
import setup_wizard


class TestSetupWizard(unittest.TestCase):
    def test_normalize_weights_sums_to_100(self):
        ratings = {
            "commute": 5,
            "price_value": 5,
            "natural_light": 4,
            "grocery": 3,
            "gym": 3,
            "parks": 2,
            "neighborhood_vibe": 4,
            "move_in_timing": 2,
        }
        weights = setup_wizard.normalize_weights(ratings)
        self.assertEqual(sum(weights.values()), 100)
        self.assertGreater(weights["commute"], weights["parks"])

    def test_normalize_weights_handles_zeros(self):
        weights = setup_wizard.normalize_weights({"a": 0, "b": 0, "c": 0})
        self.assertEqual(sum(weights.values()), 100)


class TestScoringAndParser(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / "config.example.json").read_text(encoding="utf-8"))

    def test_calc_score_prefers_cheaper_high_floor_quiet(self):
        good = {
            "neighborhood": "Chelsea",
            "street": "215 West 20th Street",
            "unit": "8B",
            "beds": 1,
            "price": 2700,
            "net_price": None,
            "available_at": "",
        }
        noisy_basement = {
            "neighborhood": "Chelsea",
            "street": "215 West 14th Street",
            "unit": "BSMT",
            "beds": 1,
            "price": 3750,
            "net_price": None,
            "available_at": "",
        }
        s_good, _ = apt_search.calc_score(good, self.config)
        s_bad, _ = apt_search.calc_score(noisy_basement, self.config)
        self.assertGreater(s_good, s_bad)
        self.assertTrue(0 <= s_good <= 100)
        self.assertTrue(0 <= s_bad <= 100)

    def test_build_srp_url(self):
        url = apt_search.build_srp_url("west-village", 3800, 0, 1, page=1)
        self.assertEqual(
            url,
            "https://streeteasy.com/for-rent/west-village/price:-3800|beds:0-1?sort_by=listed_desc&page=1",
        )

    def test_parse_rsc_and_max_street_filter(self):
        fake_html = (
            r'self.__next_f.push([1,"'
            r'\"node\":{\"urlPath\":\"/building/100-e-75-st/4a\",\"price\":3200,'
            r'\"bedroomCount\":1,\"displayUnit\":\"4A\",\"street\":\"100 East 75th Street\"}'
            r'\"node\":{\"urlPath\":\"/building/200-e-95-st/2b\",\"price\":3100,'
            r'\"bedroomCount\":1,\"displayUnit\":\"2B\",\"street\":\"200 East 95th Street\"}'
            r'"])'
        )
        results = apt_search.parse_listings(fake_html, "Upper East Side", max_price=3500, max_street=86)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["street"], "100 East 75th Street")
        self.assertEqual(results[0]["unit"], "4A")

    def test_parse_jsonld_fallback(self):
        fake_html = """
        <script type="application/ld+json">
        {
          "@graph": [
            {
              "@type": "ApartmentComplex",
              "url": "https://streeteasy.com/building/123-bleecker/3a",
              "address": {"streetAddress": "123 Bleecker Street"},
              "additionalProperty": {"value": "$3,400"},
              "photo": {"image": "https://photos.example.com/apt.jpg"}
            }
          ]
        }
        </script>
        """
        results = apt_search.parse_listings(fake_html, "West Village", max_price=3800)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["price"], 3400)
        self.assertEqual(results[0]["photo_url"], "https://photos.example.com/apt.jpg")


if __name__ == "__main__":
    unittest.main()
