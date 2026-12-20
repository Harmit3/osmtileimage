import unittest

from osmtileimage.query import conditions, log_source


class QueryFiltersTests(unittest.TestCase):
    def test_no_filters_keeps_partition_and_zoom_conditions(self):
        where, params = conditions([], None, None, None, [], [])
        self.assertEqual(
            where,
            "z >= %(zoom)i AND year=%(year)i AND month=%(month)i "
            "AND day=%(day)i AND hour=%(hour)i",
        )
        self.assertEqual(params, {})

    def test_combines_repeated_and_header_filters(self):
        where, params = conditions(
            ["CA", "US"],
            "browser%",
            "https://example.com/%",
            "app%",
            [123, 456],
            ["YYZ", "YUL"],
        )
        self.assertIn("country IN (%(country_0)s, %(country_1)s)", where)
        self.assertIn(" AND asn IN (%(asn_0)i, %(asn_1)i)", where)
        self.assertIn(" AND pop IN (%(pop_0)s, %(pop_1)s)", where)
        self.assertIn(" AND reqwith LIKE %(reqwith)s", where)
        self.assertIn(" AND useragent LIKE %(useragent)s", where)
        self.assertIn(" AND referer LIKE %(referer)s", where)
        self.assertEqual(
            params,
            {
                "country_0": "CA",
                "country_1": "US",
                "asn_0": 123,
                "asn_1": 456,
                "pop_0": "YYZ",
                "pop_1": "YUL",
                "useragent": "browser%",
                "referer": "https://example.com/%",
                "reqwith": "app%",
            },
        )

    def test_filter_values_are_parameters_not_sql(self):
        value = "x' OR '1'='1"
        where, params = conditions([], None, None, value, [], [value])
        self.assertNotIn(value, where)
        self.assertEqual(params, {"pop_0": value, "reqwith": value})

    def test_location_tables_without_request_level_filters(self):
        for layer, table in (
            ("raster", "fastly_raster_location_logs_v4"),
            ("vector", "fastly_vector_location_logs_v1"),
        ):
            with self.subTest(layer=layer):
                self.assertEqual(
                    log_source(layer, None, None, None, []),
                    (table, "SUM(requests)"),
                )

    def test_success_tables_for_each_request_level_filter(self):
        for layer, table in (
            ("raster", "fastly_raster_success_logs_v4"),
            ("vector", "fastly_vector_success_logs_v2"),
        ):
            for args in (
                ("browser%", None, None, []),
                (None, "https://example.com/%", None, []),
                (None, None, "app%", []),
                (None, None, None, [123]),
            ):
                with self.subTest(layer=layer, args=args):
                    self.assertEqual(log_source(layer, *args), (table, "COUNT(*)"))


if __name__ == "__main__":
    unittest.main()
