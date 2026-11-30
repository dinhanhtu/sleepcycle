# sleepcycle

TUI with two modes, 90-minute cycles. Python 3 stdlib only.

- **Bedtime mode** (default): future bedtimes, each with its wake-up time after 1, 2, 3 ... cycles.
- **Wake mode**: you give a wake-up time and it lists the bedtime for each cycle count, future only.

    ./sleepcycle.sh                  # TUI
    ./sleepcycle.sh -w 06:30         # TUI, starts in wake mode for 06:30
    ./sleepcycle.sh --once           # plain table, no TUI (also used when piped)
    ./sleepcycle.sh -c 3-6 -s 30 -l 0   # cycles 3..6, bedtimes every 30 min, no fall-asleep time
    ./sleepcycle.sh --hl-cycle 4 --hl-window 22:00-00:00   # move the highlights; --no-highlight turns them off

Bedtime mode highlights the x5 column (cyan) and bedtimes from 21:00 to 23:00 (green, underlined on mono
terminals); where they cross the cell is black on yellow. Times on a later day are dimmed, the `now` row is
yellow, and there is a title bar and a key footer. Colour and highlights are TUI-only; `--once` prints plain text.

Keys: `Tab` switch mode, `t` type a wake time (HH:MM, then Enter), `j`/`k` or arrows scroll, PgUp/PgDn page, `q` quit.

Fall-asleep time defaults to 15 min (`-l`): wake = bedtime + 15 + 90 x n. `+1` after a time means the next calendar day;
a wake time that already passed today means tomorrow. Bedtime-mode columns that do not fit the width are dropped.

## Android (Termius)

Termius connects over SSH, so run it on the PC: add the PC as a host (Tailscale IP), then

    ~/Develop/sleepcycle/sleepcycle.sh

Tests: `python3 -m unittest`

## Web app (PWA) in `web/`

Phone-first version of the same two views, no build step and no dependencies (plain HTML/CSS/ES modules).
Installable from the browser (Chrome: Install app; iPhone: Share, Add to Home Screen) and works offline
through a service worker. Settings (fall-asleep minutes, cycle range, highlights) are kept in `localStorage`.

    cd web && python3 -m http.server 8765    # preview at http://127.0.0.1:8765
    cd web && node --test                    # core.js tests

Deploy to Cloudflare Pages (static files only, project root is the `web/` directory):

    npx wrangler login                       # once
    npx wrangler pages deploy web --project-name sleepcycle

`web/core.js` mirrors `sleepcycle/core.py`; change both together.
