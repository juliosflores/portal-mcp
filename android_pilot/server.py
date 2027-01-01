"""The MCP server: the tools a model uses to drive the phone, and the command that starts it."""

import argparse
import contextlib
import functools
import os
import sys
import threading
import time
import unicodedata
import xml.etree.ElementTree as ET
from collections.abc import Callable
from contextlib import AbstractContextManager
from io import BytesIO
from typing import Literal, ParamSpec, TypeVar, get_args

from mcp.server import MCPServer
from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from PIL import Image as PILImage

from . import __version__
from .device import AdbDevice, Device, DeviceError, Key
from .screen import EMPTY, FLAGS, Bounds, Element, Point, RefError, Role, Snapshot

P = ParamSpec("P")
R = TypeVar("R")

Direction = Literal["up", "down", "left", "right"]

# Screenshots are sent at this fraction of the device's resolution, and tap's
# x, y are read in the same pixels.
SCREENSHOT_SCALE = 0.6  # portal-mcp: 0.3 in the original; the Portal is 1920x1080
# Model APIs count image tokens from pixel dimensions, not file size, so JPEG
# costs the same tokens as PNG with a much smaller payload. 80 keeps small UI
# text legible.
SCREENSHOT_JPEG_QUALITY = 80
LONG_PRESS_MS = 700
SWIPE_MS = 300
_SWIPE_SPAN = 0.6  # fraction of the region the finger travels

READS = ToolAnnotations(read_only_hint=True)
# A tap or a key can delete or buy something inside an app, so input is never announced as harmless.
ACTS = ToolAnnotations(read_only_hint=False, destructive_hint=True)

INSTRUCTIONS = f"""\
Drive an Android device. When available, set app_esperado to the exact package name
for tap, swipe, type, key or game controls to prevent sending input to a different app.
When an action fails, inspect the screen before deciding whether to try it again.

Call snapshot to read the screen as text. Each actionable element is one line
with a ref, a role, a label and flags, e.g. `e4 switch "Wi-Fi" [checked]`;
other visible text appears as `text "..."`. Pass refs to tap, swipe and type.
Roles: {", ".join(get_args(Role))}. Flags: {", ".join(FLAGS)}.

Refs come from the latest snapshot. Before acting, the server checks the
element is still there; if the screen changed it refuses and asks for a new
snapshot. Recheck the target if the app is changing. Set then_snapshot=true on an action
to get the resulting screen in the same reply instead of calling snapshot again.

Use screenshot only when the text isn't enough (images, maps, games, canvases).
Its pixel coordinates can be passed to tap as x, y.
"""


def create_server(
    device: Device,
    *,
    name: str = "android-pilot",
    version: str = __version__,
    instructions: str = INSTRUCTIONS,
    preparar_gesto: Callable[[], AbstractContextManager[str]] | None = None,
    alvo: Callable[[str | None, bool], AbstractContextManager[None]] | None = None,
) -> MCPServer:
    mcp = MCPServer(name, version=version, instructions=instructions)
    issued = EMPTY
    serializar = threading.RLock()

    def read(xml: str | None = None) -> Snapshot:
        try:
            return Snapshot.parse(device.ui_dump() if xml is None else xml)
        except ET.ParseError as exc:
            raise DeviceError("A leitura da tela está incompleta. Confira antes de agir.") from exc

    def observe(include_offscreen: bool = False) -> str:
        nonlocal issued
        issued = read()
        return issued.render(include_offscreen)

    @contextlib.contextmanager
    def gesto():
        if preparar_gesto is None:
            yield read()
        else:
            with preparar_gesto() as xml:
                yield read(xml)

    def locate(ref: str, live: Snapshot) -> tuple[Element, Bounds]:
        element, bounds = issued.locate(ref, live)
        if "disabled" in element.flags:
            raise RefError("O elemento está desativado. Confira a tela.")
        return element, bounds

    def normalizar(valor: str) -> str:
        return "".join(c for c in unicodedata.normalize("NFD", valor.casefold()) if not unicodedata.combining(c))

    def done(message: str, then_snapshot: bool) -> str:
        nonlocal issued
        if not then_snapshot:
            return message
        try:
            return f"{message}\n\n{observe()}"
        except (DeviceError, ValueError) as erro:
            # The input was sent. Reporting an error here would invite the model to send it again.
            issued = EMPTY
            return f"{message}\n\nA ação foi enviada, mas não consegui ler a tela ({erro}) Não repita; use snapshot ou screenshot."

    def tool(annotations: ToolAnnotations, name: str | None = None):
        def register(fn: Callable[P, R]) -> Callable[P, R]:
            # The SDK hides the message of any exception other than ToolError
            # from the model, so re-raise the failures we expect as ToolError.
            @functools.wraps(fn)
            def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
                try:
                    with serializar:
                        if alvo is not None and fn.__name__ in ("tap", "swipe", "type_text", "key"):
                            with alvo(kwargs.get("app_esperado"), fn.__name__ == "type_text"):
                                return fn(*args, **kwargs)
                        return fn(*args, **kwargs)
                except (ValueError, RefError, DeviceError) as e:
                    raise ToolError(str(e)) from e

            # Every result is plain text; structured output would send it twice.
            mcp.tool(name=name, annotations=annotations, structured_output=False)(wrapper)
            return wrapper

        return register

    @tool(READS)
    def snapshot(include_offscreen: bool = False, buscar: str | None = None, aguardar_segundos: int = 0) -> str:
        """Read the current screen as text and issue fresh refs.

        buscar: filter labels and visible text, ignoring case and accents.
        aguardar_segundos: poll for buscar for up to 30 seconds. Does not resend input.
        include_offscreen: also show elements outside the viewport (not allowed while waiting).
        """
        nonlocal issued
        termo = normalizar((buscar or "").strip())
        if not 0 <= aguardar_segundos <= 30:
            raise ValueError("Use de 0 a 30 segundos.")
        if aguardar_segundos and (not termo or include_offscreen):
            raise ValueError("Para aguardar, informe buscar e limite a busca à parte visível.")
        if not termo:
            return observe(include_offscreen)

        limite = time.monotonic() + aguardar_segundos
        while True:
            atual = read()
            cabecalho = atual.render(include_offscreen).splitlines()[0]
            encontrados = [
                (e.path, str(e))
                for e in atual.elements
                if (include_offscreen or e.bounds) and termo in normalizar(e.label)
            ]
            encontrados.extend(
                (caminho, f"text {valor!r}") for caminho, valor in atual.texts if termo in normalizar(valor)
            )
            if encontrados:
                issued = atual
                return "\n".join([cabecalho, *(linha for _, linha in sorted(encontrados))])
            restante = limite - time.monotonic()
            if restante <= 0:
                issued = EMPTY
                return cabecalho + (
                    "\nTempo esgotado. Nenhum resultado." if aguardar_segundos else "\nNenhum resultado."
                )
            time.sleep(min(0.4, restante))

    @tool(READS)
    def screenshot(regiao: list[int] | None = None) -> Image | list[str | Image]:
        """Look at the screen as an image. Prefer snapshot; use this for visual content it can't describe.

        regiao: [x1, y1, x2, y2] in pixels of the full screenshot, to zoom into small text at full resolution.
        """
        with PILImage.open(BytesIO(device.screenshot())) as image:
            size = (int(image.width * SCREENSHOT_SCALE), int(image.height * SCREENSHOT_SCALE))
            if regiao is not None:
                if len(regiao) != 4 or not (0 <= regiao[0] < regiao[2] <= size[0] and 0 <= regiao[1] < regiao[3] <= size[1]):
                    raise ValueError(f"regiao: use [x1, y1, x2, y2] dentro de {size[0]}x{size[1]}.")
                image = image.crop(tuple(round(n / SCREENSHOT_SCALE) for n in regiao))
                size = image.size
            out = BytesIO()
            # screencap PNGs carry an alpha channel, which JPEG can't store.
            resized = image.convert("RGB").resize(size, PILImage.Resampling.LANCZOS)
            resized.save(out, "JPEG", quality=SCREENSHOT_JPEG_QUALITY, optimize=True)
        foto = Image(data=out.getvalue(), format="jpeg")
        return foto if regiao is None else ["Recorte. Para tocar, use as coordenadas da foto inteira.", foto]

    @tool(ACTS)
    def tap(
        ref: str | None = None,
        x: int | None = None,
        y: int | None = None,
        hold: bool = False,
        texto: str | None = None,
        then_snapshot: bool = False,
        app_esperado: str | None = None,
    ) -> str:
        """Tap an element by ref, or a point (x, y) in screenshot pixels.

        texto: exact visible label, ignoring case and accents. Requires a single enabled match.
        hold: long-press instead, e.g. to open a context menu or start selecting.
        """

        def tocar(point: Point) -> None:
            if hold:
                device.long_press(*point, LONG_PRESS_MS)
            else:
                device.tap(*point)

        if sum((ref is not None, texto is not None, x is not None or y is not None)) > 1:
            raise ValueError("Use só uma opção: ref, texto ou coordenadas.")
        if ref is not None or texto is not None:
            with gesto() as live:
                if ref is not None:
                    element, bounds = locate(ref, live)
                else:
                    termo = normalizar((texto or "").strip())
                    candidatos = [e for e in live.elements if e.bounds and termo and normalizar(e.label) == termo]
                    if len(candidatos) != 1:
                        raise RefError(f"Encontrei {len(candidatos)} alvos visíveis. Use snapshot e escolha uma ref.")
                    element, bounds = candidatos[0], candidatos[0].bounds
                    if "disabled" in element.flags or "password" in element.flags:
                        raise RefError("Campo protegido ou desativado.")
                target = str(element)
                tocar(bounds.center)
        elif x is not None and y is not None:
            target = f"({x}, {y})"
            tocar(Point(round(x / SCREENSHOT_SCALE), round(y / SCREENSHOT_SCALE)))
        else:
            raise ValueError("pass a ref from snapshot, or both x and y")
        return done(f"{'Long-pressed' if hold else 'Tapped'} {target}", then_snapshot)

    @tool(ACTS)
    def swipe(
        direction: Direction, ref: str | None = None, then_snapshot: bool = False, app_esperado: str | None = None
    ) -> str:
        """Move a finger across the screen, or across one element such as a list, in direction.

        The content moves with the finger: "up" scrolls down to reveal what is below.
        """
        with gesto() as live:
            if ref is not None:
                element, bounds = locate(ref, live)
                target = f" across {element}"
            else:
                bounds, target = live.screen, ""
            start, end = _swipe_points(direction, bounds)
            device.swipe(*start, *end, SWIPE_MS)
        return done(f"Swiped {direction}{target}", then_snapshot)

    @tool(ACTS, name="type")
    def type_text(
        text: str,
        ref: str | None = None,
        clear: bool = False,
        submit: bool = False,
        then_snapshot: bool = False,
        app_esperado: str | None = None,
    ) -> str:
        """Type into a field. Unicode uses the Portal 0.2.0 clipboard and overwrites its contents.
        Never send secrets. For Unicode, focus a non-password EditText first.

        ref: the field to type into; it is tapped first. Without it, text goes to the focused field.
        clear: delete the field's existing text first (needs ref).
        submit: press Enter afterwards, e.g. to run a search.
        """
        if submit and not text:
            raise ValueError("Não envie um campo vazio por type.")
        if not text.isprintable() and text:
            raise ValueError("Use printable text on a single line")
        if not text.isascii() and (clear or len(text.encode()) > 3072):
            raise ValueError("Unicode: no automatic clear, up to 3072 bytes in UTF-8")
        if ref is not None:
            with gesto() as live:
                element, bounds = locate(ref, live)
                if element.role != "edit" or "password" in element.flags:
                    raise RefError("Escolha um campo de texto comum, fora de senhas.")
                device.tap(*bounds.center)
            if clear:
                device.delete_text(len(element.text))
        elif clear:
            raise ValueError("clear needs ref, to know how much text the field holds")
        device.type_text(text)
        if submit:
            device.key("ENTER")
        return done("Typed" + (" and submitted" if submit else ""), then_snapshot)

    @tool(ACTS)
    def key(key: Key, then_snapshot: bool = False, app_esperado: str | None = None) -> str:
        """Press a system or keyboard key: BACK and HOME to navigate, APP_SWITCH for recent apps."""
        device.key(key)
        return done(f"Pressed {key}", then_snapshot)

    return mcp


def _swipe_points(direction: Direction, bounds: Bounds) -> tuple[Point, Point]:
    (cx, cy), dx, dy = bounds.center, int(bounds.width * _SWIPE_SPAN / 2), int(bounds.height * _SWIPE_SPAN / 2)
    return {
        "up": (Point(cx, cy + dy), Point(cx, cy - dy)),
        "down": (Point(cx, cy - dy), Point(cx, cy + dy)),
        "left": (Point(cx + dx, cy), Point(cx - dx, cy)),
        "right": (Point(cx - dx, cy), Point(cx + dx, cy)),
    }[direction]


def main() -> None:
    parser = argparse.ArgumentParser(prog="android-pilot", description="Let an AI agent drive an Android device")
    parser.add_argument("--device", help="serial from 'adb devices' (default: the first connected device)")
    parser.add_argument(
        "--adb-path",
        default=os.environ.get("ADB_PATH"),
        help="adb binary to use (default: $ADB_PATH, then adb on PATH); set it to pin a trusted binary",
    )
    args = parser.parse_args()
    # A wrong value the user configured is fatal. Anything missing from the
    # environment (adb, the phone) is reported by the tools instead, where the
    # agent can see it, and fixing it doesn't need a restart.
    if args.adb_path:
        if not os.path.isfile(args.adb_path):
            parser.error(f"adb not found at {args.adb_path}")
        if not os.access(args.adb_path, os.X_OK):
            parser.error(f"adb at {args.adb_path} is not executable")
    device = AdbDevice(args.adb_path, args.device)
    try:
        device.connect()  # only to report the device in the client's log; stdout is the MCP transport
    except DeviceError as e:
        print(f"android-pilot: {e}; tools will keep looking when called", file=sys.stderr)
    create_server(device).run(transport="stdio")
