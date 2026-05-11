# Gicisky Tag — Home Assistant integration

A custom integration for Bluetooth e-paper price-tag style displays made by Gicisky / PickSmart.
Discovered automatically over BLE; lets you push images to the tag from Home Assistant. Image
generation is supported via a payload inspired by
[OpenEPaperLink](https://github.com/OpenEPaperLink/Home_Assistant_Integration).

> [!IMPORTANT]
> Presently, this integration is designed for the one specific tag I have which uses neither of the
> prior documented image formats. If you are trying to use a tag not supported, the
> [fpoli/gicisky-tag](https://github.com/fpoli/gicisky-tag) CLI is a useful reference.

## Features

- Auto-discovery over Bluetooth (manufacturer ID `0x5053`).
- `gicisky_tag_hass.draw_custom` — build an image from declarative elements (text, lines, rectangles, QR codes).
- `gicisky_tag_hass.write_image` — push a raw image file or base64 payload.
- Battery-voltage sensor that polls advertisement data every 30s.

## Installation

### HACS

Install via [HACS](https://hacs.xyz) by adding this repository as a custom repository (category *Integration*), or simply click the button:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Jess3Jane&repository=gicisky-tag-hass&category=integration)

### Manual

Clone the repository and copy the `custom_components` folder into your Home Assistant config folder.

```bash
git clone https://github.com/Jess3Jane/gicisky-tag-hass.git
cp -r gicisky-tag-hass/custom_components config/
```

## Setup

The integration's `manifest.json` registers a Bluetooth discovery matcher, so as soon as a Gicisky
tag is in range Home Assistant will offer it under *Settings → Devices & Services*. You can also add one manually via *Add Integration → Gicisky Tag*.

## Services

### `gicisky_tag_hass.draw_custom`

Build an image declaratively, then push it. The canvas is 250×122 by default.

| Field         | Required | Type     | Description |
| ------------- | -------- | -------- | ----------- |
| `mac_address` | yes      | string   | Tag's BLE address |
| `payload`     | yes      | list     | Drawing elements (see below) |
| `background`  | no       | string   | `white` / `black` / `red` / `#rrggbb`. Default `white`. |
| `rotate`      | no       | int      | 0, 90, 180, 270. Default 0. |
| `dither`      | no       | string   | `none` / `floydsteinberg` / `combined`. Default `none`. |

#### Element types

All elements take a `type` key plus type-specific fields. Colors accept `black`/`b`, `white`/`w`,
`red`/`r`/`accent`/`a`, or `#rrggbb`. Coordinates accept pixel ints or percentage strings (`"50%"`).

**`text`**

| Field          | Default      | Notes |
| -------------- | ------------ | ----- |
| `x`, `y`       | required (`y` defaults to `pos_y + y_padding`) | |
| `value`        | required     | The string |
| `size`         | `20`         | Point size |
| `font`         | `DejaVuSans.ttf` | TTF filename |
| `color`        | `black`      | |
| `align`        | `left`       | |
| `anchor`       | `lt`         | PIL anchor (`lt`, `mm`, `rb`, etc.) |
| `max_width`    | none         | If set, wraps; with `truncate: true` truncates with `…` instead |
| `stroke_width` | `0`          | |
| `stroke_fill`  | `white`      | |

**`line`**

| Field                          | Default | Notes |
| ------------------------------ | ------- | ----- |
| `x_start`, `x_end`             | required | |
| `y_start`, `y_end`             | y defaults to `pos_y + y_padding`, `y_end` defaults to `y_start` (horizontal line) | |
| `fill`                         | `black` | |
| `width`                        | `1`     | |
| `dashed`                       | `false` | |
| `dash_length`, `space_length`  | `5`, `3` | |

**`rectangle`**

| Field                              | Default | Notes |
| ---------------------------------- | ------- | ----- |
| `x_start`, `x_end`, `y_start`, `y_end` | required | |
| `fill`                             | none    | |
| `outline`                          | `black` | |
| `width`                            | `1`     | |
| `radius`                           | `10` if `corners` is set, else `0` | |
| `corners`                          | `all` if `radius` is set | Comma list of `top_left,top_right,bottom_right,bottom_left` |

**`qrcode`**

| Field     | Default | Notes |
| --------- | ------- | ----- |
| `x`, `y`  | required | |
| `data`    | required | The string to encode |
| `color`   | `black`  | |
| `bgcolor` | `white`  | |
| `border`  | `1`      | Quiet-zone modules |
| `boxsize` | `2`      | Pixels per module |

#### Example payload

```yaml
service: gicisky_tag_hass.draw_custom
data:
  mac_address: "FF:FF:AA:BB:CC:DD"
  dither: floydsteinberg
  payload:
    - type: rectangle
      x_start: 0
      y_start: 0
      x_end: 250
      y_end: 24
      fill: red
      outline: red
    - type: text
      x: 8
      y: 4
      size: 18
      color: white
      value: "Gicisky Tag"
    - type: text
      x: 8
      y: 34
      size: 14
      value: "Hello, Home Assistant!"
    - type: line
      x_start: 8
      x_end: 160
      y_start: 56
      y_end: 56
    - type: text
      x: 8
      y: 64
      size: 12
      value: "{{ now().strftime('%Y-%m-%d %H:%M') }}"
    - type: qrcode
      x: 174
      y: 30
      data: "https://home-assistant.io"
      boxsize: 2
      border: 1
```

### `gicisky_tag_hass.write_image`

Push a pre-made image to the tag.

| Field         | Required | Description |
| ------------- | -------- | ----------- |
| `mac_address` | yes      | Tag's BLE address |
| `image_path`  | one of   | Path to an image file (must be inside HA's allowed paths) |
| `image_data`  | one of   | Base64-encoded image bytes, or a `data:image/...;base64,…` URI |
| `rotate`      | no       | 0/90/180/270 |
| `dither`      | no       | `none` / `floydsteinberg` / `combined` |
