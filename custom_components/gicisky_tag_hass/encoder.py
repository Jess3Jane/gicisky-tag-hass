from enum import Enum
from PIL import Image
import numpy as np


BLACK_COLOR = [0, 0, 0]
WHITE_COLOR = [255, 255, 255]
RED_COLOR = [255, 0, 0]
GRAY_COLOR = [128, 128, 128]
BLUE_COLOR = [0, 0, 255]
GREEN_COLOR = [0, 255, 0]
YELLOW_COLOR = [255, 255, 0]
CYAN_COLOR = [0, 255, 255]
MAGENTA_COLOR = [255, 0, 255]


class Dither(str, Enum):
    NONE = "none"
    FLOYDSTEINBERG = "floydsteinberg"
    COMBINED = "combined"

    def __str__(self):
        return self.value


def quantize_image_simple_colors(image):
    quant_palette_image = Image.new("P", (1, 1))
    quant_palette_image.putpalette(
        BLACK_COLOR
        + WHITE_COLOR
        + RED_COLOR
        + BLUE_COLOR
        + GREEN_COLOR
        + YELLOW_COLOR
        + MAGENTA_COLOR
        + CYAN_COLOR
        + GRAY_COLOR
    )
    quant_image = image.convert("RGB").quantize(
        palette=quant_palette_image,
        dither=Image.Dither.FLOYDSTEINBERG,
    )
    return quant_image


def dither_image_bwr(image, dithering):
    if dithering not in Dither:
        raise ValueError(f"Invalid dithering parameter: {dithering}")

    if dithering in (Dither.NONE, Dither.FLOYDSTEINBERG):
        bwr_palette_image = Image.new("P", (1, 1))
        bwr_palette_image.putpalette(BLACK_COLOR + WHITE_COLOR + RED_COLOR)
        quant_image = image.convert("RGB").quantize(
            palette=bwr_palette_image,
            dither=Image.Dither.NONE if dithering == Dither.NONE else Image.Dither.FLOYDSTEINBERG,
        )
        return quant_image

    elif dithering == Dither.COMBINED:
        quant_image = quantize_image_simple_colors(image).convert("RGB")

        bw_image = image.convert("1")
        bw_bitmap = np.asarray(bw_image).astype(bool)
        assert (
            bw_bitmap.shape == image.size[::-1]
        ), f"Expected shape {image.size[::-1]}, but got {bw_bitmap.shape}"

        red_bitmap = (np.asarray(quant_image) == RED_COLOR).all(axis=-1)
        assert (
            red_bitmap.shape == image.size[::-1]
        ), f"Expected shape {image.size[::-1]}, but got {red_bitmap.shape}"

        bwr_pixels = np.zeros((*image.size[::-1], 3), dtype=np.uint8)
        bwr_pixels[red_bitmap] = RED_COLOR
        bwr_pixels[(red_bitmap == False) & bw_bitmap] = WHITE_COLOR
        bwr_pixels[(red_bitmap == False) & (bw_bitmap == False)] = BLACK_COLOR
        bwr_image = Image.fromarray(bwr_pixels, "RGB")

        return bwr_image


def encode_image(image, dithering=Dither.NONE):
    bwr_image = dither_image_bwr(image, dithering=dithering)
    bwr_pixels = np.asarray(bwr_image.convert("RGB")).astype(int)

    bw_bitmap = (bwr_pixels == WHITE_COLOR).all(axis=-1)
    bw_bitmap = np.flipud(np.rot90(bw_bitmap))
    assert (
        bw_bitmap.shape == image.size
    ), f"Expected shape {image.size}, but got {bw_bitmap.shape}"

    red_bitmap = (bwr_pixels == RED_COLOR).all(axis=-1)
    red_bitmap = np.flipud(np.rot90(red_bitmap))
    assert (
        red_bitmap.shape == image.size
    ), f"Expected shape {image.size}, but got {red_bitmap.shape}"

    width, height = image.size
    padded_width = ((width + 7) // 8) * 8

    bw_bitmap = np.pad(
        bw_bitmap,
        ((0, 0), (0, padded_width - width)),
        "constant",
        constant_values=0,
    )
    bw_data = np.packbits(bw_bitmap, axis=-1)
    red_bitmap = np.pad(
        red_bitmap,
        ((0, 0), (0, padded_width - width)),
        "constant",
        constant_values=0,
    )
    red_data = np.packbits(red_bitmap, axis=-1)

    image_data = bytearray(bw_data) + bytearray(red_data)
    return image_data
