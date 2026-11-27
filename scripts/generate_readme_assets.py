"""Deterministically generate FORGE-AI README branding, diagrams, procedural GIFs, and real demo clips."""
from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
BRANDING = ASSETS / "branding"
ANIMATIONS = ASSETS / "animations"
DEMOS = ASSETS / "demos"
SOURCE = ASSETS / "source"
PALETTE = json.loads((SOURCE / "palette.json").read_text(encoding="utf-8"))["palette"]


def hex_rgb(value: str, alpha: int | None = None) -> tuple[int, ...]:
    value = value.lstrip("#")
    r, g, b = int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
    return (r, g, b) if alpha is None else (r, g, b, alpha)


def load_font(size: int, *, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if mono:
        candidates = [
            r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        ]
    else:
        candidates = [
            r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def save_gif(frames: list[Image.Image], out_path: Path, duration_ms: int, colors: int = 96) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Build shared palette from first, middle, and last frame for smooth looping without flicker
    sample = Image.new("RGB", (frames[0].width, frames[0].height * 3))
    sample.paste(frames[0].convert("RGB"), (0, 0))
    sample.paste(frames[len(frames) // 2].convert("RGB"), (0, frames[0].height))
    sample.paste(frames[-1].convert("RGB"), (0, frames[0].height * 2))
    palette_img = sample.quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
    quantized = [f.convert("RGB").quantize(palette=palette_img, dither=Image.Dither.NONE) for f in frames]
    quantized[0].save(
        out_path,
        save_all=True,
        append_images=quantized[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
    )


def draw_hex_core(draw: ImageDraw.ImageDraw, cx: float, cy: float, radius: float, t: float, dark: bool = True) -> None:
    cyan = hex_rgb(PALETTE["cyan"] if dark else "#0284C7")
    blue = hex_rgb(PALETTE["blue"] if dark else "#2563EB")
    violet = hex_rgb(PALETTE["violet"] if dark else "#6D28D9")
    emerald = hex_rgb(PALETTE["emerald"] if dark else "#059669")
    border = hex_rgb("#1E293B" if dark else "#CBD5E1")
    panel = hex_rgb("#0B1120" if dark else "#FFFFFF")

    # Rotating dashed orbital rings (360 deg per cycle for seamless loop)
    for ring_idx, (r, segments, speed, col) in enumerate([
        (radius * 1.95, 18, 1.0, border),
        (radius * 1.56, 12, -1.0, cyan),
        (radius * 1.28, 10, 1.0, violet),
    ]):
        angle_offset = speed * t * math.tau
        arc_span = (math.tau / segments) * 0.58
        for s in range(segments):
            a0 = angle_offset + s * (math.tau / segments)
            a1 = a0 + arc_span
            draw.arc(
                [cx - r, cy - r, cx + r, cy + r],
                start=math.degrees(a0),
                end=math.degrees(a1),
                fill=col,
                width=2 if ring_idx else 1,
            )

    # Pulse glow rings
    pulse = 0.5 + 0.5 * math.sin(t * math.tau)
    glow_r = radius * (1.06 + 0.12 * pulse)
    draw.ellipse([cx - glow_r, cy - glow_r, cx + glow_r, cy + glow_r], outline=cyan, width=1)

    # Hexagon points
    pts = [
        (cx + radius * math.cos(math.radians(60 * k - 90)), cy + radius * math.sin(math.radians(60 * k - 90)))
        for k in range(6)
    ]
    draw.polygon(pts, fill=panel, outline=cyan, width=3)

    # Stylized Forge-F glyph inside core
    s = radius / 58.0
    f_poly = [
        (cx - 19 * s, cy - 26 * s),
        (cx + 22 * s, cy - 26 * s),
        (cx + 22 * s, cy - 15 * s),
        (cx - 6 * s, cy - 15 * s),
        (cx - 6 * s, cy - 4 * s),
        (cx + 15 * s, cy - 4 * s),
        (cx + 15 * s, cy + 7 * s),
        (cx - 6 * s, cy + 7 * s),
        (cx - 6 * s, cy + 27 * s),
        (cx - 19 * s, cy + 27 * s),
    ]
    draw.polygon(f_poly, fill=blue)

    # 6 vertex terminals
    node_cols = [cyan, blue, violet, emerald, blue, cyan]
    for (px, py), ncol in zip(pts, node_cols):
        nr = 4.2 * s
        draw.ellipse([px - nr, py - nr, px + nr, py + nr], fill=ncol)


def build_hero_gif(out_path: Path, dark: bool) -> None:
    W, H = 1080, 360
    n_frames = 36
    bg = hex_rgb("#050910" if dark else "#F8FAFC")
    panel = hex_rgb("#0B1120" if dark else "#EEF2FF")
    grid_col = hex_rgb("#111C30" if dark else "#DCE4F2")
    title_col = hex_rgb("#F8FAFC" if dark else "#0F172A")
    sub_col = hex_rgb("#22D3EE" if dark else "#0284C7")
    tag_col = hex_rgb("#CBD5E1" if dark else "#334155")
    sec_col = hex_rgb("#8B5CF6" if dark else "#5B21B6")
    scan_col = hex_rgb("#22D3EE" if dark else "#3B82F6")
    border = hex_rgb("#1E293B" if dark else "#CBD5E1")

    f_sub = load_font(13, bold=True, mono=True)
    f_title = load_font(68, bold=True)
    f_tag = load_font(22, bold=False)
    f_sec = load_font(15, bold=True, mono=True)

    particles = [
        ((i * 173 + 67) % W, (i * 97 + 41) % H, 1.5 + (i % 3) * 0.7, i * 0.6)
        for i in range(26)
    ]

    frames: list[Image.Image] = []
    for idx in range(n_frames):
        t = idx / n_frames
        img = Image.new("RGB", (W, H), bg)
        draw = ImageDraw.Draw(img)

        # Subtle bordered canvas
        draw.rounded_rectangle([4, 4, W - 5, H - 5], radius=18, fill=bg, outline=border, width=2)

        # Architectural grid
        for gx in range(48, W - 20, 48):
            draw.line([(gx, 8), (gx, H - 9)], fill=grid_col, width=1)
        for gy in range(45, H - 10, 45):
            draw.line([(8, gy), (W - 9, gy)], fill=grid_col, width=1)

        # Ambient particle drift (periodic sin/cos)
        for bx, by, r, ph in particles:
            px = (bx + 18 * math.sin(t * math.tau + ph)) % (W - 24) + 12
            py = (by + 12 * math.cos(t * math.tau + ph)) % (H - 24) + 12
            pcol = sub_col if int(ph * 10) % 2 == 0 else sec_col
            draw.ellipse([px - r, py - r, px + r, py + r], fill=pcol)

        # Circuit traces around emblem and right margin
        draw.line([(34, 82), (120, 82), (144, 106), (178, 106)], fill=border, width=2)
        draw.line([(34, 278), (120, 278), (144, 254), (178, 254)], fill=border, width=2)
        draw.line([(830, 72), (990, 72), (1022, 104), (1052, 104)], fill=border, width=2)
        draw.line([(820, 294), (985, 294), (1016, 262), (1052, 262)], fill=border, width=2)

        # Core hex emblem
        draw_hex_core(draw, 212, 180, 56, t, dark=dark)

        # Horizontal scanning beam behind crisp foreground typography
        scan_y = 14 + (H - 28) * t
        draw.line([(16, scan_y), (W - 16, scan_y)], fill=panel, width=4)
        draw.line([(20, scan_y), (W - 20, scan_y)], fill=scan_col, width=1)

        # Typography block
        draw.text((368, 92), "AUTONOMOUS AGENT ENGINEERING FRAMEWORK", font=f_sub, fill=sub_col)
        draw.text((368, 118), "FORGE-AI", font=f_title, fill=title_col)

        # Animated underline bar pulse
        pulse_x = 368 + 310 * (0.5 - 0.5 * math.cos(t * math.tau))
        draw.line([(368, 204), (790, 204)], fill=border, width=3)
        draw.line([(pulse_x, 204), (min(790, pulse_x + 110), 204)], fill=sub_col, width=3)

        draw.text((368, 222), PALETTE_DATA["tagline"], font=f_tag, fill=tag_col)

        # Highlight words in BUILD. EVALUATE. OPTIMIZE. FORGE.
        words = ["BUILD.", "EVALUATE.", "OPTIMIZE.", "FORGE."]
        active_w = int(t * 4) % 4
        wx = 368
        for wi, w in enumerate(words):
            w_col = sub_col if wi == active_w else sec_col
            draw.text((wx, 264), w, font=f_sec, fill=w_col)
            wx += draw.textlength(w + "  ", font=f_sec)

        frames.append(img)

    save_gif(frames, out_path, duration_ms=65, colors=80)


def build_social_preview(out_path: Path) -> None:
    W, H = 1280, 640
    img = Image.new("RGB", (W, H), hex_rgb(PALETTE["obsidian"]))
    draw = ImageDraw.Draw(img)
    border = hex_rgb("#1E293B")
    grid = hex_rgb("#0F1A2E")
    cyan = hex_rgb(PALETTE["cyan"])
    blue = hex_rgb(PALETTE["blue"])
    violet = hex_rgb(PALETTE["violet"])
    emerald = hex_rgb(PALETTE["emerald"])
    white = hex_rgb(PALETTE["white"])
    muted = hex_rgb("#CBD5E1")

    for gx in range(64, W, 64):
        draw.line([(gx, 0), (gx, H)], fill=grid, width=1)
    for gy in range(64, H, 64):
        draw.line([(0, gy), (W, gy)], fill=grid, width=1)

    draw.rounded_rectangle([28, 28, W - 29, H - 29], radius=26, fill=hex_rgb("#080E1B"), outline=border, width=2)
    draw_hex_core(draw, 250, 320, 96, 0.15, dark=True)

    f_badge = load_font(16, bold=True, mono=True)
    f_title = load_font(86, bold=True)
    f_tag = load_font(28, bold=False)
    f_pill = load_font(17, bold=True)
    f_foot = load_font(17, bold=False, mono=True)

    draw.text((430, 152), "LOCAL-FIRST AI SYSTEMS LABORATORY", font=f_badge, fill=cyan)
    draw.text((430, 186), "FORGE-AI", font=f_title, fill=white)
    draw.line([(430, 294), (960, 294)], fill=blue, width=4)
    draw.text((430, 316), "From Raw Requirements to Evaluated AI Agents.", font=f_tag, fill=muted)

    pills = [
        ("Groundability Guard", cyan),
        ("Hybrid BM25 + Cosine RAG", blue),
        ("Dual-Judge Verification", violet),
        ("58 Pytest Passing", emerald),
    ]
    px = 430
    py = 388
    for text, col in pills:
        tw = draw.textlength(text, font=f_pill) + 32
        if px + tw > W - 70:
            px = 430
            py += 48
        draw.rounded_rectangle([px, py, px + tw, py + 36], radius=10, fill=hex_rgb("#111827"), outline=col, width=2)
        draw.text((px + 16, py + 7), text, font=f_pill, fill=white)
        px += tw + 14

    draw.text((430, 524), "github.com/WAYMAKER1802/FORGE-AI  ·  Engineered by Aviral Tyagi", font=f_foot, fill=hex_rgb("#94A3B8"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)


def build_terminal_intro(out_path: Path) -> None:
    W, H = 920, 420
    lines = [
        ("> Initializing FORGE-AI...", "[CORE]", PALETTE["cyan"]),
        ("> Analyzing requirements...", "[INTAKE]", PALETTE["blue"]),
        ("> Checking document groundability...", "[GUARD]", PALETTE["emerald"]),
        ("> Generating specialized AI agent...", "[FORGE]", PALETTE["violet"]),
        ("> Constructing evaluation dataset...", "[EVALGEN]", PALETTE["cyan"]),
        ("> Executing hybrid retrieval...", "[BM25+EMB]", PALETTE["blue"]),
        ("> Running dual-judge evaluation...", "[JUDGE]", PALETTE["violet"]),
        ("> Optimizing agent configuration...", "[CRITIC]", PALETTE["amber"]),
        ("> Exporting verified artifacts...", "[EXPORT]", PALETTE["emerald"]),
    ]
    bg = hex_rgb("#070B14")
    bar = hex_rgb("#111827")
    border = hex_rgb("#1E293B")
    white = hex_rgb("#F8FAFC")
    muted = hex_rgb("#94A3B8")
    f_hdr = load_font(13, bold=True, mono=True)
    f_line = load_font(17, bold=False, mono=True)
    f_tag = load_font(14, bold=True, mono=True)

    frames: list[Image.Image] = []
    total_steps = len(lines) * 4 + 12  # ~48 frames -> light & crisp
    for step in range(total_steps):
        img = Image.new("RGB", (W, H), bg)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([6, 6, W - 7, H - 7], radius=16, fill=bg, outline=border, width=2)
        draw.rounded_rectangle([8, 8, W - 9, 46], radius=14, fill=bar)
        draw.rectangle([8, 32, W - 9, 48], fill=bar)
        draw.line([(8, 48), (W - 9, 48)], fill=border, width=1)

        for cx, col in [(28, "#EF4444"), (48, "#F59E0B"), (68, "#10B981")]:
            draw.ellipse([cx - 6, 22, cx + 6, 34], fill=hex_rgb(col))

        draw.text((92, 20), "forgeai-cli  ·  conceptual pipeline visualization", font=f_hdr, fill=muted)
        draw.rounded_rectangle([W - 216, 15, W - 20, 39], radius=6, fill=hex_rgb("#1E293B"))
        draw.text((W - 206, 20), "CONCEPTUAL PREVIEW", font=load_font(12, bold=True, mono=True), fill=hex_rgb(PALETTE["cyan"]))

        # Reveal lines progressively
        completed = min(len(lines), step // 4)
        partial_progress = (step % 4 + 1) / 4.0

        y = 68
        for idx, (cmd, badge, bcol) in enumerate(lines):
            if idx < completed:
                draw.text((28, y), cmd, font=f_line, fill=white)
                bw = draw.textlength(badge, font=f_tag) + 18
                draw.rounded_rectangle([W - 30 - bw, y - 2, W - 30, y + 23], radius=6, fill=hex_rgb("#111827"), outline=hex_rgb(bcol), width=1)
                draw.text((W - 21 - bw, y + 2), badge, font=f_tag, fill=hex_rgb(bcol))
            elif idx == completed and completed < len(lines):
                chars = max(2, int(len(cmd) * partial_progress))
                snippet = cmd[:chars]
                draw.text((28, y), snippet, font=f_line, fill=hex_rgb(PALETTE["cyan"]))
                tw = draw.textlength(snippet, font=f_line)
                if step % 2 == 0:
                    draw.rectangle([32 + tw, y + 2, 42 + tw, y + 20], fill=hex_rgb(PALETTE["cyan"]))
            y += 37

        if completed == len(lines) and step % 2 == 0:
            draw.text((28, y), "> Pipeline visualization complete (looping...)", font=f_tag, fill=hex_rgb(PALETTE["emerald"]))

        frames.append(img)

    save_gif(frames, out_path, duration_ms=115, colors=72)


def build_architecture_flow(out_path: Path) -> None:
    W, H = 1040, 520
    bg = hex_rgb("#050910")
    panel = hex_rgb("#111827")
    border = hex_rgb("#1E293B")
    white = hex_rgb("#F8FAFC")
    muted = hex_rgb("#94A3B8")
    cyan = hex_rgb(PALETTE["cyan"])
    blue = hex_rgb(PALETTE["blue"])
    violet = hex_rgb(PALETTE["violet"])
    emerald = hex_rgb(PALETTE["emerald"])
    amber = hex_rgb(PALETTE["amber"])

    f_hdr = load_font(13, bold=True, mono=True)
    f_node = load_font(14, bold=True)
    f_sub = load_font(11, bold=False)

    nodes = [
        # (x, y, w, h, title, sub, base_col)
        (36, 70, 185, 62, "Brief + Docs", "PDF, CSV, DOCX, MD", blue),
        (266, 70, 200, 62, "1. Intake", "<=5 Qs or --auto", cyan),
        (512, 70, 220, 62, "2. Groundability Guard", "Evidence coverage", cyan),
        (792, 70, 212, 62, "Early Halt (Exit 2)", "Unsupported blocked", amber),
        (110, 196, 260, 66, "3. Agent Generator", "Prompt + verified tools", violet),
        (430, 196, 290, 66, "4. Eval Generator", ">=20 isolated test cases", violet),
        (210, 318, 460, 66, "5. Generic Agent Runner", "Hybrid BM25 + Embeddings + Tools", blue),
        (36, 430, 285, 64, "6. Dual-Judge Eval", "Deterministic + Llama 3.2", cyan),
        (368, 430, 300, 64, "7. Critic & Optimizer", "Targeted patch or rollback", violet),
        (734, 430, 270, 64, "8. Final Artifacts", "agent_final.json + report", emerald),
    ]

    # Pre-baked path segments for animated packet travel
    main_route = [
        (221, 101), (266, 101), (466, 101), (512, 101),
        (622, 132), (622, 166), (240, 166), (240, 196),
        (240, 262), (240, 292), (440, 292), (440, 318),
        (440, 384), (440, 408), (178, 408), (178, 430),
        (321, 462), (368, 462), (668, 462), (734, 462),
    ]
    halt_route = [(732, 101), (792, 101)]
    loop_route = [(668, 444), (702, 444), (702, 351), (670, 351)]

    def lerp_path(pts: list[tuple[int, int]], u: float) -> tuple[float, float]:
        seg_count = len(pts) - 1
        pos = max(0.0, min(0.9999, u)) * seg_count
        i = int(pos)
        frac = pos - i
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        return x0 + (x1 - x0) * frac, y0 + (y1 - y0) * frac

    frames: list[Image.Image] = []
    n_frames = 40
    for idx in range(n_frames):
        t = idx / n_frames
        img = Image.new("RGB", (W, H), bg)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([4, 4, W - 5, H - 5], radius=18, fill=bg, outline=border, width=2)
        draw.text((36, 26), "FORGE-AI VERIFIED ARCHITECTURE FLOW", font=f_hdr, fill=cyan)
        draw.text((W - 290, 26), "ANIMATED EXECUTION CHOREOGRAPHY", font=f_hdr, fill=muted)

        # Draw static connectors
        for pts, col in [
            ([(221, 101), (266, 101)], cyan),
            ([(466, 101), (512, 101)], cyan),
            (halt_route, amber),
            ([(622, 132), (622, 166), (240, 166), (240, 196)], cyan),
            ([(622, 166), (575, 166), (575, 196)], cyan),
            ([(240, 262), (240, 292), (380, 292), (380, 318)], violet),
            ([(575, 262), (575, 292), (510, 292), (510, 318)], violet),
            ([(440, 384), (440, 408), (178, 408), (178, 430)], blue),
            ([(321, 462), (368, 462)], cyan),
            ([(668, 462), (734, 462)], emerald),
            (loop_route, violet),
        ]:
            draw.line(pts, fill=col, width=2)

        draw.text((714, 386), "Patch Loop", font=f_sub, fill=violet)

        # Draw nodes with sequential illumination based on packet progress
        active_node = int(t * len(nodes)) % len(nodes)
        for ni, (nx, ny, nw, nh, title, sub, ncol) in enumerate(nodes):
            lit = ni == active_node or (ni == len(nodes) - 1 and t > 0.8)
            fill_col = hex_rgb("#16233B") if lit else panel
            draw.rounded_rectangle([nx, ny, nx + nw, ny + nh], radius=12, fill=fill_col, outline=ncol if lit else border, width=2 if lit else 1)
            draw.text((nx + 14, ny + 12), title, font=f_node, fill=white)
            draw.text((nx + 14, ny + 36), sub, font=f_sub, fill=muted)

        # Moving glowing packets
        px, py = lerp_path(main_route, t)
        draw.ellipse([px - 8, py - 8, px + 8, py + 8], fill=cyan)
        draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=white)

        hx, hy = lerp_path(halt_route, (t * 2) % 1.0)
        draw.ellipse([hx - 5, hy - 5, hx + 5, hy + 5], fill=amber)

        lx, ly = lerp_path(loop_route, (t * 2 + 0.5) % 1.0)
        draw.ellipse([lx - 6, ly - 6, lx + 6, ly + 6], fill=violet)

        frames.append(img)

    save_gif(frames, out_path, duration_ms=80, colors=72)


def build_optimization_loop(out_path: Path) -> None:
    W, H = 1020, 380
    bg = hex_rgb("#050910")
    panel = hex_rgb("#111827")
    border = hex_rgb("#1E293B")
    white = hex_rgb("#F8FAFC")
    muted = hex_rgb("#94A3B8")
    cyan = hex_rgb(PALETTE["cyan"])
    violet = hex_rgb(PALETTE["violet"])
    emerald = hex_rgb(PALETTE["emerald"])
    amber = hex_rgb(PALETTE["amber"])

    f_hdr = load_font(13, bold=True, mono=True)
    f_stage = load_font(13, bold=True)
    f_small = load_font(12, bold=False)
    f_score = load_font(26, bold=True)

    stages = [
        ("1. Agent v0", "Initial definition"),
        ("2. Evaluation", "Isolated >=20 cases"),
        ("3. Failure Audit", "4 failure buckets"),
        ("4. Target Patch", "1 category per step"),
        ("5. Re-evaluate", "Verify strict gain"),
        ("6. Gate / Rollback", "Reject if <= before"),
    ]

    frames: list[Image.Image] = []
    n_frames = 36
    for idx in range(n_frames):
        t = idx / n_frames
        active = int(t * len(stages)) % len(stages)
        img = Image.new("RGB", (W, H), bg)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([4, 4, W - 5, H - 5], radius=18, fill=bg, outline=border, width=2)
        draw.text((34, 24), "CRITIC-OPTIMIZER LOOP · BOUNDED TO MAX 3 PATCH ITERATIONS", font=f_hdr, fill=cyan)

        # Draw 6 stage pills across top half
        sx = 34
        sy = 72
        sw, sh = 150, 76
        for i, (st_title, st_sub) in enumerate(stages):
            is_act = i == active
            col = emerald if (i == 5 and active >= 4) else (violet if i in (2, 3) else cyan)
            draw.rounded_rectangle(
                [sx, sy, sx + sw, sy + sh],
                radius=11,
                fill=hex_rgb("#16233B") if is_act else panel,
                outline=col if is_act else border,
                width=2 if is_act else 1,
            )
            draw.text((sx + 10, sy + 14), st_title, font=f_stage, fill=white)
            draw.text((sx + 10, sy + 42), st_sub, font=f_small, fill=muted)
            if i < len(stages) - 1:
                draw.line([(sx + sw, sy + 38), (sx + sw + 10, sy + 38)], fill=cyan, width=2)
            sx += sw + 10

        # Bottom-left: animated score chart (Scripted fixture progression 23/24 -> 24/24)
        draw.rounded_rectangle([34, 178, 590, 344], radius=14, fill=panel, outline=border, width=1)
        draw.text((54, 194), "SCRIPTED INTEGRATION FIXTURE RESULTS (TEST ONLY — NOT LIVE LLM)", font=load_font(12, bold=True, mono=True), fill=amber)

        # Bar comparison v0 -> v1
        progress = min(1.0, (t * 1.4))
        v0_w = int(280 * min(1.0, progress * 1.6))
        v1_w = int(292 * progress)
        draw.text((54, 234), "Round 0 (v0)", font=f_small, fill=muted)
        draw.rounded_rectangle([168, 232, 460, 254], radius=6, fill=hex_rgb("#0B1120"))
        if v0_w > 4:
            draw.rounded_rectangle([168, 232, 168 + v0_w, 254], radius=6, fill=cyan)
        draw.text((472, 233), "23/24 (95.8%)", font=f_small, fill=white)

        draw.text((54, 274), "Round 1 (v1)", font=f_small, fill=muted)
        draw.rounded_rectangle([168, 272, 460, 294], radius=6, fill=hex_rgb("#0B1120"))
        if v1_w > 4:
            draw.rounded_rectangle([168, 272, 168 + v1_w, 294], radius=6, fill=emerald)
        draw.text((472, 273), "24/24 (100%)", font=f_small, fill=emerald)

        draw.text((54, 314), "Patched: wrong_refusal -> strict improvement accepted (v0 -> v1)", font=f_small, fill=muted)

        # Bottom-right: Accept vs Rollback gate status
        draw.rounded_rectangle([614, 178, 986, 344], radius=14, fill=panel, outline=border, width=1)
        draw.text((634, 194), "GATE VERIFICATION POLICY", font=f_hdr, fill=violet)
        draw.text((634, 228), "STRICT GAIN", font=f_score, fill=emerald if active % 2 == 0 else cyan)
        draw.text((634, 266), "Accept ONLY if score_after > score_before", font=f_small, fill=white)
        draw.text((634, 290), "Equal or lower score triggers automatic rollback", font=f_small, fill=amber)
        draw.text((634, 314), "Live Ollama CPU evals kept separate in report.md", font=f_small, fill=muted)

        frames.append(img)

    save_gif(frames, out_path, duration_ms=90, colors=64)


def build_divider(out_path: Path) -> None:
    W, H = 960, 14
    bg = hex_rgb("#050910")
    rail = hex_rgb("#1E293B")
    cyan = hex_rgb(PALETTE["cyan"])
    violet = hex_rgb(PALETTE["violet"])
    frames: list[Image.Image] = []
    n_frames = 24
    for idx in range(n_frames):
        t = idx / n_frames
        img = Image.new("RGB", (W, H), bg)
        draw = ImageDraw.Draw(img)
        draw.line([(20, H // 2), (W - 20, H // 2)], fill=rail, width=2)
        px = 20 + (W - 200) * (0.5 - 0.5 * math.cos(t * math.tau))
        draw.line([(px, H // 2), (px + 160, H // 2)], fill=violet, width=2)
        draw.line([(px + 35, H // 2), (px + 125, H // 2)], fill=cyan, width=3)
        draw.ellipse([px + 76, H // 2 - 4, px + 84, H // 2 + 4], fill=cyan)
        frames.append(img)
    save_gif(frames, out_path, duration_ms=65, colors=24)


def build_footer(out_path: Path) -> None:
    W, H = 1000, 160
    bg = hex_rgb("#050910")
    border = hex_rgb("#1E293B")
    cyan = hex_rgb(PALETTE["cyan"])
    violet = hex_rgb(PALETTE["violet"])
    white = hex_rgb("#F8FAFC")
    muted = hex_rgb("#CBD5E1")
    f_title = load_font(30, bold=True)
    f_sub = load_font(15, bold=False)
    f_mono = load_font(13, bold=True, mono=True)

    frames: list[Image.Image] = []
    n_frames = 30
    for idx in range(n_frames):
        t = idx / n_frames
        img = Image.new("RGB", (W, H), bg)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([4, 4, W - 5, H - 5], radius=16, fill=bg, outline=border, width=2)

        # Dual traveling sine energy waves across bottom
        pts1 = [(x, 128 + 10 * math.sin(x * 0.018 + t * math.tau)) for x in range(20, W - 20, 12)]
        pts2 = [(x, 132 + 8 * math.cos(x * 0.022 - t * math.tau)) for x in range(20, W - 20, 12)]
        draw.line(pts2, fill=violet, width=2)
        draw.line(pts1, fill=cyan, width=2)

        draw.text((W // 2, 24), "FORGE-AI", font=f_title, fill=white, anchor="mt")
        draw.text((W // 2, 66), "Engineered by Aviral Tyagi  ·  GitHub: WAYMAKER1802", font=f_sub, fill=muted, anchor="mt")
        draw.text((W // 2, 92), "BUILD. EVALUATE. OPTIMIZE. FORGE.", font=f_mono, fill=cyan, anchor="mt")

        frames.append(img)
    save_gif(frames, out_path, duration_ms=75, colors=48)


def find_ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        exe = shutil.which("ffmpeg")
        if not exe:
            raise RuntimeError("Neither imageio_ffmpeg nor ffmpeg on PATH was found.")
        return exe


def extract_real_demos() -> None:
    video = ROOT / "demo_recording.mp4"
    if not video.is_file():
        raise FileNotFoundError(f"Missing real recording: {video}")
    ffmpeg = find_ffmpeg()
    DEMOS.mkdir(parents=True, exist_ok=True)

    def convert(args: list[str], out_gif: Path) -> None:
        subprocess.run([ffmpeg, "-y", *args, str(out_gif)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 1. Streamlit Build page + completed fixture_procurement Results scorecard (zero overlap with trap_live)
    convert(
        [
            "-ss", "1.8", "-t", "3.2", "-i", str(video),
            "-ss", "18.2", "-t", "4.8", "-i", str(video),
            "-filter_complex",
            "[0:v]setpts=0.8*PTS[v0];[1:v]setpts=0.8*PTS[v1];[v0][v1]concat=n=2:v=1:a=0,fps=7,scale=800:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=96[p];[s1][p]paletteuse=dither=bayer",
        ],
        DEMOS / "streamlit-demo.gif",
    )
    # 2. Trap Groundability Guard Halted view ONLY (12.2s -> 16.8s)
    convert(
        ["-ss", "12.2", "-t", "4.6", "-i", str(video), "-vf", "fps=7,scale=800:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=80[p];[s1][p]paletteuse=dither=bayer"],
        DEMOS / "groundability-demo.gif",
    )
    # 3. HR policy agent: brief spinner + rendered answer & leave_policy.pdf citations
    convert(
        ["-ss", "107.0", "-t", "5.5", "-i", str(video), "-vf", "fps=7,scale=800:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=80[p];[s1][p]paletteuse=dither=bayer"],
        DEMOS / "hr-agent-demo.gif",
    )
    # 4. Procurement tool execution: question (231..232s) -> $144 answer & catalogue.csv row 2 (292.5..295.8s)
    convert(
        [
            "-ss", "231", "-t", "1.2", "-i", str(video),
            "-ss", "292.5", "-t", "3.3", "-i", str(video),
            "-filter_complex",
            "[0:v]setpts=0.9*PTS[v0];[1:v]setpts=1.1*PTS[v1];[v0][v1]concat=n=2:v=1:a=0,fps=7,scale=800:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=96[p];[s1][p]paletteuse=dither=bayer",
        ],
        DEMOS / "procurement-demo.gif",
    )


PALETTE_DATA = json.loads((SOURCE / "palette.json").read_text(encoding="utf-8"))


def main() -> None:
    BRANDING.mkdir(parents=True, exist_ok=True)
    ANIMATIONS.mkdir(parents=True, exist_ok=True)
    DEMOS.mkdir(parents=True, exist_ok=True)

    build_social_preview(BRANDING / "social-preview.png")
    build_hero_gif(BRANDING / "hero-dark.gif", dark=True)
    build_hero_gif(BRANDING / "hero-light.gif", dark=False)
    build_terminal_intro(ANIMATIONS / "terminal-intro.gif")
    build_architecture_flow(ANIMATIONS / "architecture-flow.gif")
    build_optimization_loop(ANIMATIONS / "optimization-loop.gif")
    build_divider(ANIMATIONS / "neural-divider.gif")
    build_footer(ANIMATIONS / "footer.gif")
    extract_real_demos()

    print("Generated FORGE-AI assets:")
    total = 0
    for p in sorted(ASSETS.rglob("*")):
        if p.is_file() and p.suffix.lower() in {".gif", ".svg", ".png"}:
            kb = p.stat().st_size / 1024
            if p.name not in {"hero-light.gif", "social-preview.png"}:
                total += kb
            print(f"  {p.relative_to(ROOT)} : {kb:.1f} KB")
    print(f"Estimated dark-mode README visual payload (excl. hero-light & social-preview): {total / 1024:.2f} MB")


if __name__ == "__main__":
    main()
