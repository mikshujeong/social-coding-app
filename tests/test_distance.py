"""Unit tests for the IP distance feature (app/features/distance.py)."""
import unittest

from app.features import distance


class HaversineTests(unittest.TestCase):
    def test_same_point_is_zero(self):
        self.assertAlmostEqual(distance.haversine_km(14.5995, 120.9842, 14.5995, 120.9842), 0.0)

    def test_one_degree_on_equator(self):
        self.assertAlmostEqual(distance.haversine_km(0, 0, 0, 1), 111.195, places=2)

    def test_manila_to_tokyo(self):
        km = distance.haversine_km(14.5995, 120.9842, 35.6762, 139.6503)
        self.assertTrue(2950 < km < 3050, km)

    def test_symmetric(self):
        a = distance.haversine_km(10, 20, -30, 40)
        b = distance.haversine_km(-30, 40, 10, 20)
        self.assertAlmostEqual(a, b)


class UnitConversionTests(unittest.TestCase):
    def test_km_unchanged(self):
        self.assertEqual(distance.convert(100, "km"), 100)

    def test_miles(self):
        self.assertAlmostEqual(distance.convert(1.609344, "mi"), 1.0)


if __name__ == "__main__":
    unittest.main()
