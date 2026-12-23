# video-redact

**Media Tool 01 — Selective Video Redaction.** Version 0.1 (MVP).

Cover specific sensitive regions of a video, for chosen intervals, under human
direction. Local-first. The original file is never modified.

---

## Purpose

A screen recording or piece of phone footage often contains information that
cannot be published: an identification number, a date of birth, a phone number,
an address, an account identifier, a profile photo, an incoming-call banner, a
notification. The footage is still needed. The information is not.

This tool covers regions the **operator** designates, over the intervals the
operator specifies, and then measures the result to confirm the covering actually
happened.

It makes no editorial judgement about what is sensitive, and it performs no
automatic detection. There is no OCR, no identifier detection, no face
recognition. Deciding what must be hidden is the journalist's job; this tool's
job is to hide it reliably and to prove that it did.

## Privacy model

| Property | How it is enforced |
| --- | --- |
| Nothing is uploaded | No network code except a loopback-only region picker. No cloud APIs, no telemetry, no external hosts. |
| The source is never modified | Four overlapping refusals before any write. `--force` cannot override them. |
| Intermediate frames stay out of Git | The working directory refuses to be created inside a Git working tree. |
| Intermediates are removed | Deleted on success. Kept on failure, with a warning that they are sensitive. |
| Metadata is stripped by default | Source GPS coordinates, device identifiers and timestamps are dropped. `--keep-metadata` copies them, with a warning. |
| The audit manifest holds no secrets | Descriptions name the *kind* of data, never its value. Only the source's basename is recorded, never its full path. |

The region picker serves one page over HTTP on `127.0.0.1` with an ephemeral
port, guarded by a single-use random token, and exits as soon as a region is
submitted. The page embeds the frame as a data URI and references no external
resource, so the browser makes no request to anywhere but that loopback port.

Two things this tool cannot do for you:

- **Blur and pixelation are not secure.** They reduce legibility but leave the
  underlying low-frequency information intact, and both have been reversed in
  published research. For any identifier, use `solid`, which replaces the pixels
  outright. This is the default, and verification warns whenever it is not used.
- **Git history is permanent.** Do not commit source footage, extracted frames,
  or contact sheets. A file committed once cannot be reliably removed.

## Dependencies

| Requirement | Version tested | Notes |
| --- | --- | --- |
| ffmpeg + ffprobe | 8.1.2 | Required. All media work is delegated to these. |
| Python | 3.12 or newer (tested on 3.14.6) | Orchestration only. |
| **Python packages** | **none** | The runtime dependency list is deliberately empty. |
| OpenCV | optional, unverified | Only for assistive tracking. See [Moving regions](#moving-regions). |

There are no Python runtime dependencies. Everything outside ffmpeg is standard
library, which keeps the tool installable on an air-gapped machine and keeps its
supply-chain surface at zero.

## Installation

```bash
brew install ffmpeg
```

Then, from this directory:

```bash
uv venv && uv pip install -e .
```

Or run it without installing anything:

```bash
python3 -m video_redact --help
```

## Interactive workflow

```bash
video-redact recording.mp4
```

The guided flow follows the order the methodology requires, and never jumps
ahead to rendering:

1. **Inspect the file.** Duration, displayed resolution, frame rate, codecs, and
   rotation metadata.
2. **Build a contact sheet.** A self-contained HTML page of timestamped frames.
   Open it, find the moments that need covering, and read the timestamps off it.
3. **Define each redaction.** For each one: what kind of information it is, the
   interval, the mode, and the region — dragged on a real frame in your browser,
   so you never calculate pixel coordinates by hand.
4. **Review the plan**, which is written to disk before anything is rendered.
5. **Render**, to a new file.
6. **Verify**, by measuring the output's pixels.
7. **Inspect the verification sheet** and confirm by eye.

Individual steps are also available on their own:

```bash
video-redact probe   recording.mp4
video-redact inspect recording.mp4 --frames 40 --from 00:01:00 --to 00:01:30
video-redact frame   recording.mp4 --at 00:00:14.200 -o frame.png
```

Coordinates are always in **displayed** pixels — what you see in an extracted
frame. For rotated phone footage, that is not the same as the coded resolution
ffprobe reports, and the tool handles the difference for you.

## Redaction-plan format

The plan is human-readable JSON, written before rendering, and re-runnable.

```json
{
  "plan_format_version": "1",
  "source": "recording.mp4",
  "frame_width": 1280,
  "frame_height": 720,
  "duration": "00:00:12.000",
  "notes": "",
  "redactions": [
    {
      "id": "R1",
      "description": "National ID",
      "start": "00:00:02.000",
      "end": "00:00:05.000",
      "rect": { "x": 100, "y": 100, "width": 200, "height": 80 },
      "mode": "solid",
      "tracking": "static",
      "notes": ""
    }
  ]
}
```

| Field | Meaning |
| --- | --- |
| `id` | Unique label. Used by verification and the manifest. |
| `description` | The **kind** of information. Never the value. |
| `start`, `end` | `HH:MM:SS.mmm`, `MM:SS.mmm` or plain seconds. Inclusive of both ends. |
| `rect` | Displayed-frame pixels, origin top-left. |
| `mode` | `solid`, `blur` or `pixelate`. |
| `tracking` | `static`, `keyframes` or `tracked`. |
| `strength` | Optional, for `blur` and `pixelate` only. |
| `keyframes` | Required for moving regions. A time-ordered list of positions. |

Loading is strict: an unrecognised field is an error, not something to ignore. A
key misspelled as `moode` would otherwise fall back to a default, producing a
video the operator believes is redacted and which is not.

Build a plan without the interactive flow:

```bash
video-redact add recording.mp4 --id R1 --desc "National ID" \
    --from 00:00:02.000 --to 00:00:05.000 --rect 100,100,200,80 --mode solid

video-redact add recording.mp4 --id R2 --desc "Incoming call overlay" \
    --from 00:00:01.000 --to 00:00:09.000 --rect-norm 0.62,0.69,0.12,0.13 \
    --mode pixelate
```

## Rendering

```bash
video-redact render recording.mp4 --plan recording.redaction-plan.json
```

Output defaults to `recording.redacted.mp4`, beside the source. The source is
never overwritten, and `--force` only ever permits replacing a *previous output*.

Preserved: resolution, frame rate, aspect ratio, and audio — which is
stream-copied, not re-encoded, so it is bit-identical and stays in sync.
Presentation timestamps pass through unchanged, which keeps variable-frame-rate
footage aligned with its audio.

Encoding defaults to `libx264 -crf 18 -preset slow`, yuv420p, with `+faststart`.
Whatever settings were used are recorded in the manifest.

### Redaction modes

| Mode | Mechanism | Guarantees unreadability |
| --- | --- | --- |
| `solid` | Opaque filled rectangle | **Yes.** The pixels are replaced. |
| `blur` | Strong Gaussian blur of the region | No |
| `pixelate` | Block averaging of the region | No |

`solid` is the default and the right choice for identifiers.

### Moving regions

For a region that moves, define keyframes — a time-ordered list of positions,
interpolated between. This path is tested.

Automatic tracking (`opencv-python`, CSRT) is also implemented, but is **not
verified in this release**: OpenCV is absent from the environment this tool was
developed against, so that code path has never been executed. It is contained by
design — the tracker only ever proposes keyframes for you to review, and
rendering then uses the same tested keyframe path. It cannot reach an output
file without passing through a human. If it loses the object it stops and says
where, rather than guessing across the gap. Every box it proposes is inflated by
a margin, because a box that trails a moving object exposes an edge of exactly
what was meant to be hidden.

## Verification

Rendering is not the end of the workflow. A zero exit status from ffmpeg proves
nothing: a filtergraph can be syntactically perfect, encode cleanly, and still
leave a region exposed.

After every render the tool measures the actual output:

- duration against the source, within a two-frame tolerance
- displayed geometry and frame rate unchanged
- audio present, and audio/video durations and start times still aligned
- **integrity** by decoding every frame and packet, which is what distinguishes
  an intact file from one whose container merely parses
- **coverage**, per redaction, by measuring pixels inside the interval
- **bleed**, per redaction, by measuring the region just outside the interval

Coverage is measured **per frame, over every frame of each interval**, and gated
on the *least-changed* frame. The average is useless here: a redaction present
for only the first third of its interval averages 13.4 dB region PSNR —
indistinguishable from a perfect redaction — while its per-frame maximum is
66.4 dB.

Thresholds were calibrated by measurement, not chosen. Region PSNR against the
source, in dB, where lower means more thoroughly changed:

| Region state | Worst frame in interval |
| --- | --- |
| Covered, solid | 8.8 |
| Covered, pixelated | 16.3 |
| Covered, blurred (weakest pass) | 24.7 |
| **— gate at 40 dB —** | |
| Phantom region, never applied | 60.1 |
| Redaction lapsing mid-interval | 66.4 |
| No redaction at all | inf |

Worst pass 24.7 against best failure 60.1, so the gate sits in a wide empty gap.

A `solid` redaction is additionally checked for **flatness** of the output
region. Covering an already-black region changes nothing, so a difference test
alone would report that correct redaction as a failure.

Anything that cannot be confirmed is escalated, not guessed at. Coverage that
cannot be established fails. Coverage that is weak or intermittent is marked
**REVIEW** and the run does not report success. Coverage *outside* the requested
interval is only a warning: covering too much is a cosmetic defect, covering too
little is a disclosure.

Exit codes: `0` verified, `1` refused or errored, `3` rendered but **not
verified**.

Verify an existing output at any time:

```bash
video-redact verify recording.mp4 --plan plan.json --output recording.redacted.mp4
```

## Audit artifact

Each render writes `<output>.manifest.json` beside the video, recording source
and output filenames and SHA-256 hashes, sizes, the processing timestamp, the
tool and ffmpeg versions, every redaction record, the exact encoder settings, the
filtergraph used, and the full verification result.

It never contains the sensitive values themselves. Record `"National ID"`, not
`"1234567890"`. A crude heuristic warns when a description contains a long run of
digits, but the wording is the operator's responsibility.

## Worked example

Synthetic throughout. No real footage, and no real personal data.

```bash
# Build a 12-second test clip with ffmpeg's own pattern generator.
ffmpeg -f lavfi -i testsrc2=size=1280x720:rate=30 \
       -f lavfi -i sine=frequency=440:sample_rate=48000 \
       -t 12 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest clip.mp4

# Three redactions, mixed modes and overlapping intervals.
python3 -m video_redact add clip.mp4 --id R1 --desc "National ID" \
    --from 00:00:02.000 --to 00:00:05.000 --rect 100,100,200,80 --mode solid
python3 -m video_redact add clip.mp4 --id R2 --desc "Profile photo" \
    --from 00:00:03.000 --to 00:00:07.000 --rect 400,300,200,100 --mode blur
python3 -m video_redact add clip.mp4 --id R3 --desc "Incoming call overlay" \
    --from 00:00:01.000 --to 00:00:09.000 --rect-norm 0.62,0.69,0.12,0.13 \
    --mode pixelate

python3 -m video_redact render clip.mp4 --yes
```

Which reports:

```
VERIFIED: 8 passed, 3 warning(s), 0 needing review, 0 failed
  warn    [R2] strength advisory: mode 'blur' reduces legibility but does not
          destroy the underlying pixels. For an identifier, prefer 'solid'.
  pass    duration: source 00:00:12.000, output 00:00:12.000 (difference 0.000s)
  pass    a/v sync: video 12.000s, audio 12.000s (drift 0.000s)
  pass    integrity: every frame and packet decoded without error
  pass    [R1] coverage (solid): region is uniformly filled across the interval
          (worst luma spread 0.0 at 00:00:02.067)
  pass    [R2] coverage (blur): region differs from the source throughout the
          interval (weakest point 00:00:06.933: mean difference 7.8,
          normalised 0.116 against source detail 67)
```

## Limitations

Known and deliberate:

1. **No automatic detection.** By design. Finding the sensitive content is the
   operator's job. See non-goals below.
2. **Blur and pixelate are not irreversible.** Use `solid` for identifiers.
3. **Rectangles only.** No polygons, ellipses or feathered masks.
4. **Tracking is unverified** in this release, and OpenCV is not installed.
   Prefer hand-defined keyframes.
5. **Audio is untouched.** Preserved exactly. Audio redaction is a separate
   future capability.
6. **The whole video is re-encoded.** Necessary to alter any frame, and it costs
   one generation of quality. Non-redacted regions were measured as
   numerically indistinguishable from the source (mean difference below 0.02).
7. **Silent bit-level corruption is undetectable by ffmpeg alone.** 4 KB of
   randomised bytes inside an mp4's `mdat` box produced no diagnostics, exit zero
   and a full frame count, while genuinely corrupting pixels. The manifest records
   the output hash for exactly this reason: re-verify the hash before publishing.
8. **`--quick` skips the full decode pass**, so corruption later in the file
   would not be detected. It is reported as a warning when used.
9. **Non-right-angle rotation metadata** is treated as unrotated, with a warning.
10. **10-bit sources are rendered as 8-bit.** `drawbox` forces 8-bit regardless,
    and the output is pinned to `yuv420p` for compatibility. This is a quality
    limitation, not a privacy one.
11. **Contact sheets are HTML, not tiled images.** ffmpeg's `drawtext` needs
    libfreetype, which many Homebrew builds — including the one tested — omit, so
    ffmpeg cannot burn timestamp labels into a tiled sheet. Unlabelled tiles
    would defeat the purpose, since the point is to read a timestamp off a frame.

## Non-goals for v0.1

Not built, and deliberately so: automatic PII OCR, national-ID or phone-number
detection, general face anonymisation, licence-plate detection, speech redaction,
transcription, subtitle editing, geolocation analysis, nonlinear editing, cloud
processing, generative video editing.

## Tests

```bash
uv pip install -e '.[dev]'
pytest
```

Tests generate their own synthetic media with ffmpeg at run time. No video
fixtures are committed, and no real footage or personal data appears anywhere in
the tests or in this document. Tests needing the binaries are marked `ffmpeg` and
skip cleanly without them:

```bash
pytest -m "not ffmpeg"
```
