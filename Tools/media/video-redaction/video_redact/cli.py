"""Command-line interface.

Two ways in, as the methodology requires:

* ``video-redact <video>`` runs the guided workflow, walking an operator from
  inspection through plan approval, rendering and verification.
* the individual subcommands, and ``render --plan``, allow a fully
  non-interactive run from an approved plan file.

The guided path refuses to run without a terminal, rather than silently
proceeding with defaults on decisions that determine whether sensitive
information is covered.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Final, Sequence

from . import __version__
from .errors import SafetyError, VideoRedactError
from .ffmpeg import FFmpegTools, discover_tools
from .geometry import Rect
from .inspect import DEFAULT_SHEET_FRAMES, build_contact_sheet, extract_frame
from .manifest import build_manifest, write_manifest
from .paths import assert_output_safe, assert_source_readable, default_output_path
from .picker import pick_region
from .plan import (
    RedactionMode,
    RedactionPlan,
    RedactionRecord,
    TrackingMode,
    scan_for_probable_sensitive_values,
)
from .probe import MediaInfo, probe_media
from .render import RenderSettings, build_render_argv, render
from .timecode import format_timecode, parse_timecode
from .verify import Status, build_verification_sheet, verify_output
from .workspace import Workspace

__all__ = ["main"]

logger = logging.getLogger("video_redact")

_PLAN_SUFFIX: Final[str] = ".redaction-plan.json"
_EXIT_OK: Final[int] = 0
_EXIT_ERROR: Final[int] = 1
_EXIT_UNVERIFIED: Final[int] = 3


# --------------------------------------------------------------------------- #
# argument parsing
# --------------------------------------------------------------------------- #


def _global_options() -> argparse.ArgumentParser:
    """Options accepted either before or after the subcommand.

    Defaults are SUPPRESS so that an option parsed on the main parser is not
    silently overwritten by the subparser's default when both define it. Callers
    read these with :func:`getattr` and an explicit fallback.
    """
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "-v", "--verbose", action="store_true", default=argparse.SUPPRESS,
        help="debug logging",
    )
    shared.add_argument(
        "--work-dir", type=Path, default=argparse.SUPPRESS,
        help="base for the temporary working directory (must be outside any Git tree)",
    )
    shared.add_argument(
        "--preserve-work", action="store_true", default=argparse.SUPPRESS,
        help="keep intermediate frames; they are unredacted stills, so delete them yourself",
    )
    return shared


def _build_parser() -> argparse.ArgumentParser:
    shared = _global_options()
    parser = argparse.ArgumentParser(
        prog="video-redact",
        parents=[shared],
        description=(
            "Redact regions of a video. The original is never modified. "
            "Nothing leaves this machine."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  video-redact clip.mp4                      guided workflow\n"
            "  video-redact probe clip.mp4                show properties\n"
            "  video-redact inspect clip.mp4 --frames 40  contact sheet\n"
            "  video-redact frame clip.mp4 --at 00:00:14  one exact frame\n"
            "  video-redact add clip.mp4 --id R1 --desc 'National ID' \\\n"
            "      --from 00:00:14.2 --to 00:00:21.5 --rect 420,300,260,48\n"
            "  video-redact render clip.mp4 --plan clip.redaction-plan.json\n"
        ),
    )
    parser.add_argument("--version", action="version", version=f"video-redact {__version__}")

    sub = parser.add_subparsers(dest="command")

    guided = sub.add_parser("guided", parents=[shared], help="guided interactive workflow (the default)")
    guided.add_argument("video", type=Path)
    _add_output_args(guided)

    probe_cmd = sub.add_parser("probe", parents=[shared], help="show technical properties")
    probe_cmd.add_argument("video", type=Path)

    inspect_cmd = sub.add_parser(
        "inspect", parents=[shared], help="build a timestamped contact sheet"
    )
    inspect_cmd.add_argument("video", type=Path)
    inspect_cmd.add_argument("--frames", type=int, default=DEFAULT_SHEET_FRAMES)
    inspect_cmd.add_argument("--from", dest="start", default=None, help="denser range start")
    inspect_cmd.add_argument("--to", dest="end", default=None, help="denser range end")
    inspect_cmd.add_argument("-o", "--out", type=Path, default=None, help="output .html path")

    frame_cmd = sub.add_parser("frame", parents=[shared], help="extract one frame at an exact timestamp")
    frame_cmd.add_argument("video", type=Path)
    frame_cmd.add_argument("--at", required=True, help="timestamp, e.g. 00:00:14.200")
    frame_cmd.add_argument("-o", "--out", type=Path, default=None)

    add_cmd = sub.add_parser("add", parents=[shared], help="append a redaction to a plan")
    add_cmd.add_argument("video", type=Path)
    add_cmd.add_argument("--plan", type=Path, default=None)
    add_cmd.add_argument("--id", dest="rid", required=True)
    add_cmd.add_argument("--desc", required=True, help="kind of information, never its value")
    add_cmd.add_argument("--from", dest="start", required=True)
    add_cmd.add_argument("--to", dest="end", required=True)
    add_cmd.add_argument("--rect", default=None, help="x,y,w,h in displayed pixels")
    add_cmd.add_argument("--rect-norm", default=None, help="x,y,w,h as 0.0-1.0 fractions")
    add_cmd.add_argument("--pick", action="store_true", help="choose the region in a browser")
    add_cmd.add_argument(
        "--mode", choices=[str(m) for m in RedactionMode], default=str(RedactionMode.SOLID)
    )
    add_cmd.add_argument("--strength", type=int, default=None)
    add_cmd.add_argument("--notes", default="")

    render_cmd = sub.add_parser("render", parents=[shared], help="render from a plan, then verify")
    render_cmd.add_argument("video", type=Path)
    render_cmd.add_argument("--plan", type=Path, default=None)
    _add_output_args(render_cmd)

    verify_cmd = sub.add_parser("verify", parents=[shared], help="verify an existing output against a plan")
    verify_cmd.add_argument("video", type=Path, help="the original source")
    verify_cmd.add_argument("--plan", type=Path, required=True)
    verify_cmd.add_argument("--output", type=Path, required=True, help="the redacted file")
    verify_cmd.add_argument("--quick", action="store_true", help="skip the full decode pass")

    return parser


def _add_output_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-o", "--out", type=Path, default=None, help="output video path")
    parser.add_argument("--force", action="store_true", help="replace an existing output")
    parser.add_argument("--crf", type=int, default=18, help="x264 quality, lower is better")
    parser.add_argument("--preset", default="slow")
    parser.add_argument(
        "--keep-metadata",
        action="store_true",
        help="copy source metadata into the output (may include GPS and device data)",
    )
    parser.add_argument("--quick", action="store_true", help="skip the full decode pass")
    parser.add_argument("--yes", action="store_true", help="do not prompt for confirmation")


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #


def _parse_rect_arg(text: str, *, normalized: bool, info: MediaInfo) -> Rect:
    parts = [p.strip() for p in text.replace(" ", ",").split(",") if p.strip()]
    if len(parts) != 4:
        raise SafetyError(
            f"Expected four comma-separated values (x,y,width,height), got {text!r}"
        )
    if normalized:
        values = [float(p) for p in parts]
        return Rect.from_normalized(
            values[0], values[1], values[2], values[3],
            frame_width=info.display_width, frame_height=info.display_height,
        )
    try:
        numbers = [int(p) for p in parts]
    except ValueError as exc:
        raise SafetyError(
            f"Pixel coordinates must be whole numbers, got {text!r}. Use --rect-norm "
            f"for fractional coordinates."
        ) from exc
    return Rect(x=numbers[0], y=numbers[1], width=numbers[2], height=numbers[3])


def _plan_path_for(video: Path, explicit: Path | None) -> Path:
    if explicit is not None:
        return explicit
    return video.with_name(video.stem + _PLAN_SUFFIX)


def _load_or_new_plan(path: Path, info: MediaInfo) -> RedactionPlan:
    if path.is_file():
        plan = RedactionPlan.load(path)
        logger.info("Loaded plan %s (%d redaction(s))", path, len(plan.records))
        return plan
    return RedactionPlan(
        source=info.path.name,
        frame_width=info.display_width,
        frame_height=info.display_height,
        duration=info.duration,
    )


def _render_settings(args: argparse.Namespace) -> RenderSettings:
    return RenderSettings(
        crf=getattr(args, "crf", 18),
        preset=getattr(args, "preset", "slow"),
        strip_metadata=not getattr(args, "keep_metadata", False),
    )


def _print_plan(plan: RedactionPlan) -> None:
    print(f"\nRedaction plan for {plan.source} ({len(plan.records)} redaction(s)):")
    if not plan.records:
        print("  (none yet)")
        return
    for record in plan.records:
        guarantee = "" if record.mode.guarantees_unreadable else "  [not guaranteed unreadable]"
        print(
            f"  {record.id:<6} {format_timecode(record.start)} - {format_timecode(record.end)}  "
            f"{str(record.rect):<20} {str(record.mode):<9} {record.description}{guarantee}"
        )


def _warn_sensitive(plan: RedactionPlan) -> None:
    for warning in scan_for_probable_sensitive_values(plan):
        logger.warning("%s", warning)


def _confirm(question: str, *, assume_yes: bool) -> bool:
    if assume_yes:
        return True
    if not sys.stdin.isatty():
        raise SafetyError(
            f"{question} needs confirmation, but there is no terminal attached. "
            f"Re-run with --yes to proceed without prompting."
        )
    try:
        answer = input(f"{question} [y/N] ").strip().lower()
    except EOFError:
        return False
    return answer in ("y", "yes")


def _ask(prompt: str, *, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    try:
        answer = input(f"{prompt}{suffix}: ").strip()
    except EOFError:
        return default
    return answer or default


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #


def _cmd_probe(args: argparse.Namespace, tools: FFmpegTools) -> int:
    source = assert_source_readable(args.video)
    info = probe_media(tools, source)
    print(f"\n{info.path.name}")
    print(info.summary())
    if info.is_rotated:
        print(
            "\n  Note: all coordinates you supply are in DISPLAYED pixels, matching\n"
            "  what you see in an extracted frame, not the coded dimensions."
        )
    return _EXIT_OK


def _cmd_inspect(args: argparse.Namespace, tools: FFmpegTools, ws: Workspace) -> int:
    source = assert_source_readable(args.video)
    info = probe_media(tools, source)
    start = parse_timecode(args.start) if args.start else None
    end = parse_timecode(args.end) if args.end else None

    destination = args.out or ws.path("contact-sheet.html")
    sheet = build_contact_sheet(
        tools, info, destination,
        count=args.frames, start=start, end=end,
        frames_dir=ws.subdir("sheet-frames"),
    )
    print(f"\nContact sheet: {sheet}")
    print("  Open it, find the moments needing redaction, and note their timestamps.")
    if not args.out:
        print("  It is inside the temporary working directory; pass -o to keep it.")
    return _EXIT_OK


def _cmd_frame(args: argparse.Namespace, tools: FFmpegTools, ws: Workspace) -> int:
    source = assert_source_readable(args.video)
    info = probe_media(tools, source)
    timestamp = parse_timecode(args.at)
    destination = args.out or ws.path(f"frame-{format_timecode(timestamp).replace(':', '-')}.png")
    frame = extract_frame(tools, info.path, timestamp, destination)
    print(f"\nFrame at {frame.label}: {frame.path}")
    print(f"  Frame is {info.display_width}x{info.display_height} displayed pixels.")
    return _EXIT_OK


def _cmd_add(args: argparse.Namespace, tools: FFmpegTools, ws: Workspace) -> int:
    source = assert_source_readable(args.video)
    info = probe_media(tools, source)
    plan_path = _plan_path_for(source, args.plan)
    plan = _load_or_new_plan(plan_path, info)

    start = parse_timecode(args.start)
    end = parse_timecode(args.end)

    if args.pick:
        rect = _pick_for_interval(tools, info, ws, start, end, args.desc)
    elif args.rect:
        rect = _parse_rect_arg(args.rect, normalized=False, info=info)
    elif args.rect_norm:
        rect = _parse_rect_arg(args.rect_norm, normalized=True, info=info)
    else:
        raise SafetyError("Supply a region with --rect, --rect-norm, or --pick.")

    record = RedactionRecord(
        id=args.rid,
        description=args.desc,
        start=start,
        end=end,
        rect=rect,
        mode=RedactionMode(args.mode),
        tracking=TrackingMode.STATIC,
        notes=args.notes,
        strength=args.strength,
    )
    plan = RedactionPlan(
        source=plan.source,
        frame_width=info.display_width,
        frame_height=info.display_height,
        duration=info.duration,
        records=(*plan.records, record),
        source_sha256=plan.source_sha256,
        notes=plan.notes,
    )
    plan.save(plan_path)
    _warn_sensitive(plan)
    _print_plan(plan)
    print(f"\nPlan saved: {plan_path}")
    return _EXIT_OK


def _pick_for_interval(
    tools: FFmpegTools,
    info: MediaInfo,
    ws: Workspace,
    start: float,
    end: float,
    description: str,
) -> Rect:
    midpoint = (start + end) / 2.0
    frame_path = ws.path("pick", f"frame-{midpoint:.3f}.png")
    frame = extract_frame(tools, info.path, midpoint, frame_path)
    print(f"\nOpening the region picker for the frame at {frame.label} ...")
    return pick_region(
        frame.path,
        frame_width=info.display_width,
        frame_height=info.display_height,
        timestamp_label=frame.label,
        description=description,
    )


def _cmd_render(args: argparse.Namespace, tools: FFmpegTools, ws: Workspace) -> int:
    source = assert_source_readable(args.video)
    info = probe_media(tools, source)
    plan_path = _plan_path_for(source, args.plan)
    if not plan_path.is_file():
        raise SafetyError(
            f"No plan found at {plan_path}. Build one with 'video-redact "
            f"{source.name}' or 'video-redact add'."
        )
    plan = RedactionPlan.load(plan_path)
    return _render_and_verify(args, tools, ws, info, plan, plan_path)


def _cmd_verify(args: argparse.Namespace, tools: FFmpegTools, ws: Workspace) -> int:
    source = assert_source_readable(args.video)
    info = probe_media(tools, source)
    plan = RedactionPlan.load(args.plan)
    plan = plan.validate_against_media(
        width=info.display_width, height=info.display_height, duration=info.duration
    )
    output = Path(args.output)
    if not output.is_file():
        raise SafetyError(f"Output to verify does not exist: {output}")

    report = verify_output(tools, plan, info, output, deep=not args.quick)
    sheet = build_verification_sheet(
        tools, plan, output, report,
        ws.path("verification.html"), frames_dir=ws.subdir("verify-frames"),
    )
    report.sheet = sheet
    _report_verification(report)
    return _EXIT_OK if report.ok else _EXIT_UNVERIFIED


def _render_and_verify(
    args: argparse.Namespace,
    tools: FFmpegTools,
    ws: Workspace,
    info: MediaInfo,
    plan: RedactionPlan,
    plan_path: Path,
) -> int:
    plan = plan.validate_against_media(
        width=info.display_width, height=info.display_height, duration=info.duration
    )
    if not plan.records:
        raise SafetyError("The plan contains no redactions; there is nothing to render.")

    output = assert_output_safe(
        info.path,
        args.out or default_output_path(info.path),
        allow_existing=args.force,
    )
    settings = _render_settings(args)

    _print_plan(plan)
    _warn_sensitive(plan)
    print(f"\n  source   {info.path}")
    print(f"  output   {output}")
    print(f"  encoding {settings.describe()}")
    if not settings.strip_metadata:
        logger.warning(
            "Source metadata will be copied into the output. It may contain GPS "
            "coordinates, device identifiers and creation timestamps."
        )

    # The plan is written before rendering, so what was approved is on disk.
    plan.save(plan_path)
    print(f"  plan     {plan_path}")

    if not _confirm("\nRender now?", assume_yes=args.yes):
        print("Nothing was rendered. The plan is saved and can be rendered later.")
        return _EXIT_OK

    result = render(tools, plan, info, output, settings=settings, overwrite=args.force)
    print(f"\nRendered: {result.output}")

    print("Verifying the output ...")
    report = verify_output(tools, plan, info, output, deep=not args.quick)
    sheet = build_verification_sheet(
        tools, plan, output, report,
        ws.path("verification.html"), frames_dir=ws.subdir("verify-frames"),
    )
    report.sheet = sheet

    manifest = build_manifest(
        plan=plan,
        source_info=info,
        output=output,
        settings=result.settings,
        report=report,
        tool_version=__version__,
        ffmpeg_version=tools.ffmpeg_version,
        filter_complex=result.filter_complex,
    )
    manifest_path = write_manifest(manifest, output)

    _report_verification(report)
    print(f"\n  manifest {manifest_path}")
    print(f"  source unchanged: {info.path}")
    return _EXIT_OK if report.ok else _EXIT_UNVERIFIED


def _report_verification(report) -> None:  # noqa: ANN001 - VerificationReport
    print()
    print(report.render())
    if report.sheet is not None:
        print(f"\n  verification sheet: {report.sheet}")
        print("  Open it and confirm by eye that every outlined region is covered.")
    if not report.ok:
        print(
            "\n  THE OUTPUT IS NOT VERIFIED. Do not publish it. Review the items "
            "marked FAIL or REVIEW above, correct the plan, and render again."
        )


def _cmd_guided(args: argparse.Namespace, tools: FFmpegTools, ws: Workspace) -> int:
    if not sys.stdin.isatty():
        raise SafetyError(
            "The guided workflow needs a terminal. For unattended use, build a "
            "plan file and run 'video-redact render <video> --plan <plan>'."
        )

    source = assert_source_readable(args.video)
    info = probe_media(tools, source)

    print(f"\n=== {info.path.name} ===")
    print(info.summary())
    print(
        "\nCoordinates are in DISPLAYED pixels, matching extracted frames.\n"
        "The source file will not be modified."
    )

    plan_path = _plan_path_for(source, None)
    plan = _load_or_new_plan(plan_path, info)
    if plan.records:
        _print_plan(plan)
        if not _confirm("Continue adding to this existing plan?", assume_yes=False):
            plan = RedactionPlan(
                source=info.path.name,
                frame_width=info.display_width,
                frame_height=info.display_height,
                duration=info.duration,
            )

    if _confirm("\nBuild a contact sheet to locate the sensitive moments?", assume_yes=False):
        sheet = build_contact_sheet(
            tools, info, ws.path("contact-sheet.html"),
            frames_dir=ws.subdir("sheet-frames"),
        )
        print(f"\n  Contact sheet: {sheet}")
        print("  Open it in a browser, then note the timestamps you need.")

    records = list(plan.records)
    while True:
        if not _confirm(
            f"\nAdd a redaction? ({len(records)} defined so far)", assume_yes=False
        ):
            break
        try:
            records.append(_prompt_record(tools, info, ws, len(records) + 1))
        except VideoRedactError as exc:
            print(f"  Not added: {exc}")
            continue
        print(f"  Added {records[-1].id}.")

    if not records:
        print("\nNo redactions defined. Nothing to render.")
        return _EXIT_OK

    plan = RedactionPlan(
        source=info.path.name,
        frame_width=info.display_width,
        frame_height=info.display_height,
        duration=info.duration,
        records=tuple(records),
    )

    args.out = args.out or None
    args.force = getattr(args, "force", False)
    args.yes = False
    return _render_and_verify(args, tools, ws, info, plan, plan_path)


def _prompt_record(
    tools: FFmpegTools, info: MediaInfo, ws: Workspace, index: int
) -> RedactionRecord:
    rid = _ask("  id", default=f"R{index}")
    description = _ask("  what kind of information (not the value)")
    if not description:
        raise SafetyError("A description is required.")
    start = parse_timecode(_ask("  start time, e.g. 00:00:14.200"))
    end = parse_timecode(_ask("  end time"))

    mode_text = _ask(
        "  mode: solid (guaranteed), blur, pixelate", default=str(RedactionMode.SOLID)
    )
    mode = RedactionMode(mode_text)
    if not mode.guarantees_unreadable:
        print(
            "    Note: blur and pixelation reduce legibility but do not destroy the\n"
            "    pixels. For an identifier, 'solid' is the safe choice."
        )

    how = _ask("  region: (p)ick in browser or type x,y,w,h", default="p")
    if how.lower().startswith("p"):
        rect = _pick_for_interval(tools, info, ws, start, end, description)
    else:
        rect = _parse_rect_arg(how, normalized=False, info=info)

    return RedactionRecord(
        id=rid,
        description=description,
        start=start,
        end=end,
        rect=rect,
        mode=mode,
        tracking=TrackingMode.STATIC,
    )


# --------------------------------------------------------------------------- #
# entry point
# --------------------------------------------------------------------------- #


_COMMANDS: Final[frozenset[str]] = frozenset(
    {"guided", "probe", "inspect", "frame", "add", "render", "verify"}
)


def _normalise_argv(argv: Sequence[str]) -> list[str]:
    """Allow ``video-redact <video>`` as shorthand for the guided workflow.

    Scanning for "the first token that does not start with a dash" is wrong,
    because an option's *value* also does not start with a dash: given
    ``--work-dir /tmp/x clip.mp4`` that approach treats ``/tmp/x`` as the
    subcommand. Global options are therefore peeled off with the shared parser
    first, and only what remains is examined.
    """
    items = list(argv)
    if any(item in _COMMANDS for item in items):
        return items

    _, remainder = _global_options().parse_known_args(items)
    if any(not token.startswith("-") for token in remainder):
        return ["guided", *items]
    return items


def main(argv: Sequence[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if not raw:
        _build_parser().print_help()
        return _EXIT_OK

    parser = _build_parser()
    args = parser.parse_args(_normalise_argv(raw))

    # Read with getattr: the shared options use SUPPRESS defaults so that a value
    # given before the subcommand is not clobbered by the subparser.
    verbose: bool = getattr(args, "verbose", False)
    work_dir: Path | None = getattr(args, "work_dir", None)
    preserve_work: bool = getattr(args, "preserve_work", False)

    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(levelname)s %(message)s",
        stream=sys.stderr,
    )
    if not verbose:
        logging.getLogger("video_redact").setLevel(logging.INFO)

    try:
        tools = discover_tools()
        logger.debug("using %s", tools.describe())

        if args.command == "probe":
            return _cmd_probe(args, tools)

        with Workspace(base=work_dir, preserve=preserve_work) as ws:
            handlers = {
                "inspect": _cmd_inspect,
                "frame": _cmd_frame,
                "add": _cmd_add,
                "render": _cmd_render,
                "verify": _cmd_verify,
                "guided": _cmd_guided,
            }
            handler = handlers.get(args.command)
            if handler is None:
                parser.print_help()
                return _EXIT_OK
            return handler(args, tools, ws)

    except SafetyError as exc:
        print(f"\nRefused: {exc}", file=sys.stderr)
        return _EXIT_ERROR
    except VideoRedactError as exc:
        print(f"\nError: {exc}", file=sys.stderr)
        return _EXIT_ERROR
    except KeyboardInterrupt:
        print("\nInterrupted. The source file was not modified.", file=sys.stderr)
        return _EXIT_ERROR
