"""Check bundled showroom data without importing the Agent or starting the app."""

import unittest

from app.tools.store_locator import find_nearest_stores


class StoreDatasetTests(unittest.TestCase):
    def test_loads_four_supported_hanoi_stores_from_project_data(self):
        result = find_nearest_stores(latitude=21.02, longitude=105.82, radius_km=100, limit=100)
        self.assertEqual(result["count"], 4)
        self.assertEqual(len({item["location_id"] for item in result["stores"]}), 4)
        self.assertTrue(all(item["province_city"] == "Hà Nội" for item in result["stores"]))
        self.assertTrue(all(item["dealer_id"] == "huy_hieu" for item in result["stores"]))
        distances = [item["distance_km"] for item in result["stores"]]
        self.assertEqual(distances, sorted(distances))
        self.assertTrue(result["is_estimate"])

    def test_each_showroom_is_nearest_when_origin_is_its_pin(self):
        items = find_nearest_stores(latitude=21.02, longitude=105.82, radius_km=100)["stores"]
        for item in items:
            with self.subTest(location_id=item["location_id"]):
                result = find_nearest_stores(latitude=item["latitude"], longitude=item["longitude"], radius_km=100)
                self.assertEqual(result["stores"][0]["location_id"], item["location_id"])
                self.assertEqual(result["stores"][0]["distance_km"], 0)
                self.assertEqual(result["stores"][0]["live_open_status"], "unknown")
                self.assertTrue(result["stores"][0]["source_url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
