"""地图、道具和角色目录的结构与摘要测试。"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from town_catalog import catalog_hash, get_catalog, item_catalog  # noqa: E402


class TestTownCatalog(unittest.TestCase):
    def test_catalog_has_distinct_world_content(self):
        catalog = get_catalog()
        self.assertEqual(catalog["town_id"], "mistline-town")
        self.assertGreaterEqual(len(catalog["map"]["districts"]), 4)
        self.assertGreaterEqual(len(catalog["props"]), 4)
        self.assertEqual(set(catalog["npc_profiles"]), {"张三", "李四", "王五"})

    def test_catalog_hash_is_stable_and_exposed(self):
        catalog = get_catalog()
        self.assertEqual(catalog["catalog_hash"], catalog_hash())
        self.assertEqual(len(catalog["catalog_hash"]), 64)
        self.assertEqual(catalog["catalog_hash"], get_catalog()["catalog_hash"])

    def test_item_catalog_has_governance_item(self):
        items = item_catalog()
        self.assertTrue(any(item["kind"] == "governance" for item in items))
        self.assertEqual(len({item["id"] for item in items}), len(items))


if __name__ == "__main__":
    unittest.main(verbosity=2)
