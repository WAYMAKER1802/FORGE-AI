# FORGE-AI Visual Assets Source & Regeneration

All visual assets in `assets/` are deterministically generated from code and real repository artifacts — never hand-edited binaries without source provenance.

## Design System Tokens
Defined in `assets/source/palette.json`:
- Obsidian Black: `#050910` | Deep Navy: `#0B1120` | Slate Panel: `#111827`
- Electric Cyan: `#22D3EE` | Neon Blue: `#3B82F6` | Plasma Violet: `#8B5CF6`
- Emerald Green: `#10B981` | Amber Orange: `#F59E0B` | Primary White: `#F8FAFC`

## Reproducing All Assets
Requires development dependencies only (`Pillow`, plus `imageio-ffmpeg` or `ffmpeg` in PATH; core runtime `requirements.txt` remains untouched):

```powershell
.\.venv\Scripts\python.exe scripts\generate_readme_assets.py
```

### Real Video Sources
- `assets/demos/streamlit-demo.gif`, `groundability-demo.gif`, `hr-agent-demo.gif`, and `procurement-demo.gif` are extracted directly from the recorded Streamlit walkthrough `demo_recording.mp4`.
- Conceptual animations (`terminal-intro.gif`, `architecture-flow.gif`, `optimization-loop.gif`) illustrate architecture and loop behavior cleanly without overwriting or fabricating repository metrics.
