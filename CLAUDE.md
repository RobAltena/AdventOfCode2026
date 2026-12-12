# AoC 2026

Advent of Code 2026 solutions in Python, with an optional animated HTML visualization per day.

## Layout

```
Python/DayN.py     solution for day N (prints "Day N, part 1: ..." and "Day N, part 2: ...")
html/DayN.html     optional animation of the solution (markup, page CSS and puzzle code)
index.html         landing page (GitHub Pages): one <li> per day linking clips/DayN.mp4, html/DayN.html and Python/DayN.py
README.md          GitHub front page: how the repo was built, thumbnail grid of the days
clips/DayN.mp4     compressed clip of the day's animation, linked from index.html
clips/DayN.jpg     480px thumbnail used by README.md
tools/render.mjs   renders a page's recording mode to video (headless Chrome + virtual clock + ffmpeg)
common/aoc.css     shared look for all day pages
common/aoc.js      shared runtime for all day pages (window.AoC)
Inputs/DayN.txt    personal puzzle input (gitignored via /Inputs; never copy it into other files)
```

The puzzle text is not stored in the repo. Ask the user for it (or for the rules) before solving or reviewing a new day; don't guess the puzzle from the input.

## Daily workflow

1. **Puzzle text.** The user usually pastes it into `Python/DayN.py` as a `"""` docstring (Part 1 first; Part 2 appended later as a second docstring). Read it from there; if the file is empty, ask for it.
2. **Examples first.** Solve Part 1 and later Part 2 against the puzzle's examples and check the expected answers. `Inputs/DayN.txt` may not exist yet; if it's missing, run only the examples. Only run the input for a part if all the examples are solved correctly.
3. **Real input.** Once `Inputs/DayN.txt` exists, print the answers. Part 2 often reuses Part 1's function; check it against its own example too.
4. **Visualization.** Build `html/DayN.html` (see below) and check it in headless Chrome.
5. **Clean up `Python/DayN.py`** to the final layout (see Solution conventions): remove the pasted puzzle text and the example checks, then re-run to confirm the answers are unchanged.
6. **Clip.** Render it yourself; the user does not record anything. `tools/render.mjs` plays the page's recording mode on a virtual clock and screenshots every frame into a 1920px master video:
   - Serve the repo root (`-m http.server <port>` with the conda env's Python) and start headless Chrome with `--remote-debugging-port=<cdp>`, a temp `--user-data-dir` and `--hide-scrollbars`, both in the background.
   - `node tools/render.mjs <cdp> http://127.0.0.1:<port>/html/DayN.html <aspect> <recDur> <temp>/raw_dayN.mp4`. Pick the aspect that suits the page (1:1 for most days, 16:9 for wide boards) and a `recDur` from the page's `#recDur` options so the whole clip lands near 30 s (the script prints the length; re-render if it is far off). Rendering takes a few minutes.
   - Check it before publishing: a contact sheet of frames (`ffmpeg -vf "fps=1/4,scale=640:-2,tile=3x3"`), and the final frame's answers against `Python/DayN.py`.
   - Stop the server and Chrome, keep the master in the temp folder, and make the web copy and thumbnail (no audio track):
   ```
   ffmpeg -i <master> -an -vf "scale=1280:960:force_original_aspect_ratio=decrease:flags=lanczos,scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -preset slow -crf 28 -pix_fmt yuv420p -movflags +faststart clips/DayN.mp4
   ffmpeg -ss <70% of duration> -i <master> -frames:v 1 -vf "scale=480:360:force_original_aspect_ratio=decrease:flags=lanczos" -q:v 4 clips/DayN.jpg
   ```
7. **Index.** Add the day to `index.html` (copy the previous `<li>`: number, title, one-line tagline, the video link, `**` once both parts are solved; the star total counts itself) and to the README's thumbnail grid (`clips/DayN.jpg`, linking to the clip). Day pages are published without inputs, so their loader tells visitors to bring their own.

Pasted text may lack a trailing newline: when appending code to `Python/DayN.py`, make sure it doesn't land on the docstring's closing `"""` line.

## Running Python

`python` on PATH is the Microsoft Store stub and does not work. Use the conda env (matches `.vscode/settings.json`).

Solutions locate their input relative to the script:
`Path(__file__).resolve().parent.parent / "Inputs" / "DayN.txt"`.

Node is also installed (v24) and is handy for syntax-checking or cross-checking page JavaScript.

## Solution conventions

- Standard library only; keep it short and readable.
- Final layout (Day 3 and Day 4 are the models): input path at the top (`current_dir = Path(__file__).resolve().parent`, `file_path = current_dir.parent / "Inputs" / "DayN.txt"`), read the input, Part 1 code and `print(f'Day N, part 1: ...')`, then a `# --- Part Two ---` section ending in `print(f'Day N, part 2: ...')`. No puzzle text, no example checks.
- When reviewing, check edge cases against the real input (e.g. ties at a cut-off for `most_common`) and say whether they actually occur.
- Verify any answer shown in a visualization matches `Python/DayN.py` output.

## Day visualizations (`html/DayN.html`)

Start from the most recent day's page and keep its markup skeleton (`#loader`, controls, `#frame` with garland/header/stats/board/`#results`, footer): the shared runtime looks those elements up by id.

Shared code:

- `common/aoc.css`: theme, garland, header, controls, loader, results and the recording-mode basics. A page links it, then adds its own `<style>` for its board/side-panel layout, its recording-mode grid (`body.rec #frame`, `.tall`, `.wide`) and its media queries (media queries stay in the pages so their cascade order against page rules is unchanged).
- `common/aoc.js`: a classic `<script>` (not a module, so pages still work from `file://`) defining `window.AoC`. It owns garland, snow, loader, Play/Step/Finish/Reset, speed slider, recording mode, the results count-up, the main loop and boot. The page reads shared state from `AoC.state` (`phase`, `playing`, `rec`, `showStart`, `gen`, `speed`; read-only) and calls `AoC.start({...})` with its hooks: `day`, `parse`, `load`, `layout`, `reset`, `started`, `finished`, `step`, `skip`, `frame`, `speed`, `recSpeed`, `results`, `doneText`, `showMs`, plus optional ones; the full list is documented at the top of `aoc.js`.
- Changing shared code affects every day: re-check all pages afterwards. A day that needs different behaviour gets a new hook or option, not a copy of the runtime.

Pattern:

- Only external resources: the Source Code Pro Google Font and `../common/`.
- Look: AoC-style dark navy (`#0f0f23`), glowing green `AoC 2026` title, `--- Day N: Title ---`, gold/ice accents, snow, twinkling garland, Christmas theme. Answers shown as "Your puzzle answer was `X`." with a gold star when solved.
- Input: tries `fetch('../Inputs/DayN.txt')` (works when served), else shows a loader (file picker, drag-drop, paste). Do not embed the input.
- Main visual drawn on `<canvas>` with pre-rendered sprites; DOM for stats/side panels. Respect `prefers-reduced-motion`.
- Controls: Play/Pause (Space), Step, Finish, Reset, speed slider.
- Mirror the Python logic exactly (including tie-breaking) and compute answers with BigInt.
- Recording mode for LinkedIn clips: fixed-aspect frame (1:1, 4:5, 16:9) scaled via `--fs`, controls hidden, Space starts, R replays, F fullscreen, Esc exits, hints shown outside the frame. Total clip ≈ 30 s. Each part opens with a few slow steps, then speeds up.
- Before designing the views, compute stats about the real input (sizes, answer distribution, where the interesting events happen) with a throwaway script in a temp folder, so the layout fits the data.
- Async work started by a page (timers, promises) must check `AoC.state.gen` is unchanged before acting, like the runtime's results code does; otherwise a stale run can act after Reset.

Visual check: headless Chrome driven by a small Node CDP script (Node has built-in `WebSocket`/`fetch`) to click controls, send keys and capture screenshots. Keep such scripts and screenshots in a temp folder, not in the repo, and clean up afterwards. Emulating `prefers-reduced-motion: reduce` (CDP `Emulation.setEmulatedMedia`) turns off snow and twinkling, which makes screenshots repeatable. For refactors, capture element rects, computed styles and canvas hashes before and after from `git show HEAD:` copies and diff them; differences of 1–3 colour levels in a few pixels are anti-aliasing noise.

## Environment notes

- Windows; PowerShell 5.1 is the primary shell, Git Bash also available.
- Git repository (`main` branch); `/Inputs` is gitignored.
