from collections.abc import Sequence


def conditions(
    require_countries: list[str],
    useragent: str | None,
    referer: str | None,
    reqwith: str | None,
    require_asns: list[int],
    require_pops: list[str],
) -> tuple[str, dict[str, int | str]]:
    clauses = [
        "z >= %(zoom)i",
        "year=%(year)i",
        "month=%(month)i",
        "day=%(day)i",
        "hour=%(hour)i",
    ]
    params: dict[str, int | str] = {}

    in_filters: tuple[tuple[str, Sequence[int | str], str], ...] = (
        ("country", require_countries, "s"),
        ("asn", require_asns, "i"),
        ("pop", require_pops, "s"),
    )
    for column, values, format_code in in_filters:
        if values:
            placeholders = []
            for index, value in enumerate(values):
                key = f"{column}_{index}"
                placeholders.append(f"%({key}){format_code}")
                params[key] = value
            clauses.append(f"{column} IN ({', '.join(placeholders)})")

    for column, value in (
        ("useragent", useragent),
        ("referer", referer),
        ("reqwith", reqwith),
    ):
        if value:
            clauses.append(f"{column} LIKE %({column})s")
            params[column] = value

    return " AND ".join(clauses), params


def log_source(
    layer: str,
    useragent: str | None,
    referer: str | None,
    reqwith: str | None,
    require_asns: list[int],
) -> tuple[str, str]:
    # POP and country are available in location logs; ASN and request headers
    # require the per-request success logs.
    detailed = bool(require_asns) or any(
        value is not None for value in (useragent, referer, reqwith)
    )
    if layer == "raster":
        if detailed:
            return "fastly_raster_success_logs_v4", "COUNT(*)"
        return "fastly_raster_location_logs_v4", "SUM(requests)"
    if layer == "vector":
        if detailed:
            return "fastly_vector_success_logs_v2", "COUNT(*)"
        return "fastly_vector_location_logs_v1", "SUM(requests)"
    raise ValueError(f"Unknown layer: {layer}")
