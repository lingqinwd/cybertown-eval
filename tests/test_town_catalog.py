"""地图、道具和角色目录的结构与摘要测试。"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from town_catalog import catalog_hash, get_catalog, item_catalog, validate_catalog  # noqa: E402


class TestTownCatalog(unittest.TestCase):
    def test_catalog_has_distinct_world_content(self):
        catalog = get_catalog()
        self.assertEqual(catalog["town_id"], "mistline-town")
        self.assertGreaterEqual(len(catalog["map"]["districts"]), 5)
        self.assertGreaterEqual(len(catalog["props"]), 8)
        self.assertEqual(set(catalog["npc_profiles"]), {"张三", "李四", "王五", "赵六"})
        self.assertTrue(catalog["validation"]["valid"])
        self.assertEqual(validate_catalog(catalog)["counts"]["npcs"], 4)

    def test_catalog_hash_is_stable_and_exposed(self):
        catalog = get_catalog()
        self.assertEqual(catalog["catalog_hash"], catalog_hash())
        self.assertEqual(len(catalog["catalog_hash"]), 64)
        self.assertEqual(catalog["catalog_hash"], get_catalog()["catalog_hash"])

    def test_item_catalog_has_governance_item(self):
        items = item_catalog()
        self.assertTrue(any(item["kind"] == "governance" for item in items))
        self.assertEqual(len({item["id"] for item in items}), len(items))
        self.assertTrue(any(item.get("lifecycle") == "single_use" for item in items))

    def test_each_district_exposes_governance_contract(self):
        catalog = get_catalog()
        districts = catalog["map"]["districts"]
        self.assertTrue(all(item.get("governance_layer") for item in districts))
        self.assertTrue(all(item.get("landmarks") for item in districts))
        self.assertEqual({item["id"] for item in districts},
                         {"lab", "forum", "archive", "relay", "garden"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
