# OpenStreetMap Tile Access Images

This software generates heatmaps showing accesses of OpenStreetMap tiles.

<!-- Created with
osmtileimage --zoom 9 --start 2026-10-01T00:00:00 --end 2026-10-01T23:00:00 --max 1000000 --prefix example-
ffmpeg -framerate 12 -pattern_type glob -i 'example-*.png' -plays 0 -vf "split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse" example.apng
apngopt example.apng
mv example_opt.png example.png
osmtileimage --zoom 9 --start 2026-10-01T12:00:00 --end 2026-10-01T12:00:00 -->
<div align="center">

<img src="example.png" width="512" height="512" />

</div>

## Usage

```sh
AWS_PROFILE=osm-service-logs osmtileimage
```

This will generate a 4096x4096 px image showing raster tile requests for the most recent hour that data is available for and save it as `tiles-YYYY-MM-DD-HH.png`

### Options

#### `--layer`
Default: `raster`

Define the layer to query logs for. Valid values: `raster`, `vector`


#### `--start`
Default: The most recent hour which has aggregated logs

Timestamp to start image generation at, inclusive. Truncated down to a 1 hour resolution.

Only periods that have been aggregated by ofastlylog can have images generated

#### `--end`
Default: The most recent hour which has aggregated logs

Timestamp to end image generation at, inclusive. Truncated down to a 1 hour resolution.

Only periods that have been aggregated by ofastlylog can have images generated

#### `--max`
Max value for the color scale. By default the max value is the maximum value found in the data but when comparing images from different times you want a fixed maximum.

#### `--linear-width`
Default: 10

Width of the linear portion of the color scale. This adjusts how very low values are displayed.

#### `--require-country`
Default: none

Filter to tile requests from a specific country. The value must be a two letter country code used by Fastly. To filter to multiple countries, use the option multiple times.

### `--useragent`
Default: none

Filters to tile requests where the user agent is SQL LIKE this string.

#### `--reqwith`
Default: none

Filter tile requests by the HTTP X-Requested-With header using SQL LIKE.

#### `--require-asn`
Default: none

Filter to requests from a client autonomous system number (ASN), given as an integer.
Repeat the option to match any of several ASNs.

#### `--require-pop`
Default: none

Filter to requests served by a Fastly point of presence (POP), using its code as
stored in the logs (case-sensitive). Repeat the option to match any of several POPs.

For example:

```sh
osmtileimage --require-country CA --require-asn 64500 --require-asn 64501 --require-pop YYZ --require-pop YUL --reqwith 'org.example.%'
```

Different filter types are combined with AND. Multiple values for a single
ASN, POP or country filter are combined with OR. ASN and X-Requested-With
filters use the per-request success logs; POP alone can use the aggregated
location logs.

#### `--prefix`
Default: `tiles-`

Prefix for the image name. May contain `/` for directories.


#### `--zoom`
Default: 12
osmtileimage will restrict the query to this zoom and higher and convert all tile views to views at this zoom.

The image will be 2<super>zoom</super> pixels in both directions.

### Improving image size

If sending images to other it can help to run them through oxipng. This cuts the size down to about half of before. A good set of options is

```sh
oxipng -p -s -a -f 0 --zc 12 tiles-*.png
```
