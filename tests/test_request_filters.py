import unittest
from typing import cast
from unittest.mock import patch

from typer.testing import CliRunner

from osmtileimage import app


class RequestFiltersTest(unittest.TestCase):
    def query(self, *args: str) -> tuple[str, dict[str, int | str | None]]:
        with (
            patch("osmtileimage.connect") as connect,
            patch("osmtileimage.Image.fromarray"),
        ):
            conn = connect.return_value.__enter__.return_value
            cursor = conn.cursor.return_value.__enter__.return_value
            cursor.__iter__.return_value = iter([])
            result = CliRunner().invoke(app, ["--zoom", "0", "--max", "1", *args])
            self.assertEqual(result.exit_code, 0, repr(result.exception))
            cursor.execute.assert_called_once()
            return cast(
                tuple[str, dict[str, int | str | None]],
                cursor.execute.call_args.args,
            )

    def test_default_uses_location_tables(self) -> None:
        for layer, table in (
            ("raster", "fastly_raster_location_logs_v4"),
            ("vector", "fastly_vector_location_logs_v1"),
        ):
            with self.subTest(layer=layer):
                sql, _ = self.query("--layer", layer)
                self.assertIn(f"FROM logs.{table}", sql)
                self.assertIn("SUM(requests) AS requests", sql)
                self.assertNotIn("asn IN", sql)
                self.assertNotIn("pop IN", sql)
                self.assertNotIn("reqwith LIKE", sql)

    def test_repeated_pop_uses_location_tables_and_bound_values(self) -> None:
        for layer, table in (
            ("raster", "fastly_raster_location_logs_v4"),
            ("vector", "fastly_vector_location_logs_v1"),
        ):
            with self.subTest(layer=layer):
                sql, params = self.query(
                    "--layer", layer, "--require-pop", "YYZ", "--require-pop", "L'HR"
                )
                self.assertIn(f"FROM logs.{table}", sql)
                self.assertIn("SUM(requests) AS requests", sql)
                self.assertIn("pop IN (%(pop_0)s, %(pop_1)s)", sql)
                self.assertEqual(params["pop_0"], "YYZ")
                self.assertEqual(params["pop_1"], "L'HR")
                self.assertNotIn("L'HR", sql)

    def test_asn_and_reqwith_individually_use_success_tables(self) -> None:
        for layer, table in (
            ("raster", "fastly_raster_success_logs_v4"),
            ("vector", "fastly_vector_success_logs_v2"),
        ):
            for option, value, predicate in (
                ("--require-asn", "64500", "asn IN (%(asn_0)i)"),
                ("--reqwith", "org.example.%", "reqwith LIKE %(reqwith)s"),
            ):
                with self.subTest(layer=layer, option=option):
                    sql, params = self.query("--layer", layer, option, value)
                    self.assertIn(f"FROM logs.{table}", sql)
                    self.assertIn("COUNT(*) AS requests", sql)
                    self.assertIn(predicate, sql)
                    if option == "--require-asn":
                        self.assertEqual(params["asn_0"], 64500)
                    else:
                        self.assertEqual(params["reqwith"], value)

    def test_combined_filters(self) -> None:
        sql, params = self.query(
            "--require-country",
            "ca",
            "--require-country",
            "us",
            "--useragent",
            "Example%",
            "--referer",
            "https://example.org/%",
            "--reqwith",
            "org.example.%",
            "--require-asn",
            "64500",
            "--require-asn",
            "64501",
            "--require-pop",
            "YYZ",
            "--require-pop",
            "YUL",
        )
        self.assertIn("FROM logs.fastly_raster_success_logs_v4", sql)
        self.assertIn("country IN ('CA', 'US')", sql)
        self.assertIn("useragent LIKE %(useragent)s", sql)
        self.assertIn("referer LIKE %(referer)s", sql)
        self.assertIn("reqwith LIKE %(reqwith)s", sql)
        self.assertIn("asn IN (%(asn_0)i, %(asn_1)i)", sql)
        self.assertIn("pop IN (%(pop_0)s, %(pop_1)s)", sql)
        self.assertEqual(params["asn_0"], 64500)
        self.assertEqual(params["asn_1"], 64501)
        self.assertEqual(params["pop_0"], "YYZ")
        self.assertEqual(params["pop_1"], "YUL")

    def test_invalid_asn_rejected_before_connecting(self) -> None:
        for value in ("not-a-number", "-1"):
            with self.subTest(value=value), patch("osmtileimage.connect") as connect:
                result = CliRunner().invoke(app, ["--require-asn", value])
                self.assertEqual(result.exit_code, 2)
                connect.assert_not_called()
