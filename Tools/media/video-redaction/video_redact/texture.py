"""The privacy texture: a replacement fill that is generated, never derived.

A solid black rectangle is unimpeachable and ugly. It reads as censorship, it
flattens a published frame, and over a large region such as an on-screen
keyboard it looks like a dead slab. This module produces an alternative that is
pleasant to look at and gives up nothing.

The security argument is structural, not statistical. The texture chain takes
**no video input at all**: it begins at a ``color`` source, which synthesises a
constant neutral grey from a hex literal, and everything after it is a
pseudo-random perturbation of that constant. The source video is not an operand
of any filter in the chain. There is therefore no coefficient anywhere that
could carry a source pixel into the region, and no threshold or strength setting
that could be got wrong in a way that lets one through. The texture is then
composited with ``overlay`` on an input carrying no alpha channel, which is a
straight copy of the patch over the base -- not a blend.

This is the same guarantee ``solid`` makes, arrived at the same way. ``solid``
fills with one generated constant; ``privacy-texture`` fills with many generated
values drawn around that constant. Neither reads the pixels it covers.

Two properties worth stating explicitly, because they are the ones an attacker
would probe:

* **Temporal averaging recovers nothing.** The texture is re-drawn several times
  a second, so averaging many frames of a covered region converges on the base
  grey. It converges on the base grey whatever was underneath, because what was
  underneath never entered the computation.
* **Spatial structure carries nothing.** Each pixel's value is drawn
  independently of its neighbours and of the frame beneath. The texture has no
  edges, gradients or block structure that could correlate with covered content.

The parameters live here, in one place, because render-time generation and
verify-time measurement have to agree about them. Verification asserts that
every pixel of a covered region lies inside the band this module declares, and
that the region correlates with the source at essentially zero. Both bounds are
derived from the constants below.

Calibration, measured against ffmpeg 8.1.2 with x264 at crf 14 (levels quoted as
coded luma, which is what ``signalstats`` reports):

    level ~48     12.5%   darker micro-particles
    level ~58     74.4%   charcoal base
    level ~68      8.1%   lighter micro-particles
    levels 38, 78  ~5%    sparse outliers

Roughly four neighbouring dark neutral tones, about three quarters of the area
sitting on the base. Chroma is untouched by the generator, so the texture is
exactly neutral before encoding and near-neutral after it.
"""

from __future__ import annotations

from typing import Final

__all__ = [
    "texture_source_chain",
    "TEXTURE_BASE_HEX",
    "TEXTURE_UPDATE_RATE",
    "TEXTURE_NOISE",
    "TEXTURE_CENTRE",
    "TEXTURE_STEP",
    "TEXTURE_CLIP_LO",
    "TEXTURE_CLIP_HI",
    "LUMA_BAND_LO",
    "LUMA_BAND_HI",
    "CHROMA_DEVIATION_MAX",
    "SOURCE_CORRELATION_MAX",
    "MIN_TEXTURE_SPREAD",
    "describe_texture",
]

# A neutral grey: red, green and blue are equal, so the generated chroma planes
# sit exactly on 128 and the texture cannot introduce a colour cast.
TEXTURE_BASE_HEX: Final[str] = "0x303030"

# How often the texture is re-drawn, in hertz. The overlay holds the most recent
# texture frame between updates, so this is independent of the video's frame
# rate. Low enough to read as slow evolution rather than television static.
TEXTURE_UPDATE_RATE: Final[float] = 2.5

# Amplitude of the generated perturbation, on ffmpeg's 0-100 noise scale.
TEXTURE_NOISE: Final[int] = 8

# Quantisation, in coded luma. Snapping the perturbation to a small ladder of
# neighbouring tones is what produces discrete micro-particles rather than
# continuous film grain.
TEXTURE_CENTRE: Final[int] = 58
TEXTURE_STEP: Final[int] = 10
TEXTURE_CLIP_LO: Final[int] = 38
TEXTURE_CLIP_HI: Final[int] = 78

# Verification bounds. The generator cannot emit a coded luma outside
# [TEXTURE_CLIP_LO, TEXTURE_CLIP_HI]; the encoder overshoots by a few levels at
# the edges of flat regions, so the band checked in the output is widened.
# Anything from the source would land far outside this: the covered material
# includes white browser chrome and pale form fields at coded luma above 200.
_ENCODER_TOLERANCE: Final[int] = 12
LUMA_BAND_LO: Final[int] = TEXTURE_CLIP_LO - _ENCODER_TOLERANCE
LUMA_BAND_HI: Final[int] = TEXTURE_CLIP_HI + _ENCODER_TOLERANCE

# Maximum permitted departure of either chroma plane from neutral. The generator
# never touches chroma, so any real deviation means something other than the
# texture reached the region.
CHROMA_DEVIATION_MAX: Final[float] = 10.0

# Maximum permitted absolute Pearson correlation between the covered region and
# the same region of the source. Independent generation gives a value near zero.
# Any alpha blend, however slight, would drive this towards one, because the
# texture is nearly constant and the source is not.
SOURCE_CORRELATION_MAX: Final[float] = 0.20

# A covered region must actually carry texture. A region that came out perfectly
# flat would mean the generator degenerated to a constant, which is still safe
# but is not what was asked for, and more usefully catches a chain that silently
# lost its noise stage.
MIN_TEXTURE_SPREAD: Final[float] = 6.0


def _quantise_expression() -> str:
    """The lutyuv luma expression: snap to a ladder, then bound.

    Written without spaces or commas that would need escaping, and using only
    numeric literals derived from the constants above, so nothing operator
    supplied can reach it.
    """
    return (
        f"clip({TEXTURE_CENTRE}+{TEXTURE_STEP}"
        f"*round((val-{TEXTURE_CENTRE})/{TEXTURE_STEP})"
        f",{TEXTURE_CLIP_LO},{TEXTURE_CLIP_HI})"
    )


def texture_source_chain(width: int, height: int, duration: float, seed: int) -> str:
    """A self-contained filter chain that generates one texture patch.

    The chain has no input pad. It starts at a ``color`` source and ends at a
    quantised, temporally varying grey field of exactly ``width`` x ``height``.

    Args:
        width: patch width in pixels.
        height: patch height in pixels.
        duration: seconds the patch must last. Padded, because a texture that
            ends early would freeze on its final frame for the remainder of the
            interval and stop evolving.
        seed: generator seed. Distinct per redaction so that two adjacent
            regions do not display the same pattern.

    Returns:
        The chain, without input or output labels.
    """
    span = max(1.0, duration + 1.0)
    return (
        f"color=c={TEXTURE_BASE_HEX}:s={int(width)}x{int(height)}"
        f":r={TEXTURE_UPDATE_RATE:g}:d={span:.3f}"
        f",format=yuv420p"
        f",noise=c0s={TEXTURE_NOISE}:c0f=t:c0_seed={int(seed)}"
        f",lutyuv=y='{_quantise_expression()}'"
    )


def describe_texture() -> str:
    """One line for the manifest and the operator's console."""
    return (
        f"generated charcoal texture: base {TEXTURE_BASE_HEX}, "
        f"noise {TEXTURE_NOISE} at {TEXTURE_UPDATE_RATE:g} Hz, "
        f"quantised to steps of {TEXTURE_STEP} coded luma "
        f"clipped to [{TEXTURE_CLIP_LO},{TEXTURE_CLIP_HI}]; "
        f"no source pixel is an input to the chain"
    )
