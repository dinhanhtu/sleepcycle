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

Deploy to https://sleep.ninosh.us as Workers static assets (`wrangler.jsonc` serves `web/` and attaches the domain):

    npx wrangler login                       # once
    npx wrangler deploy

`web/core.js` mirrors `sleepcycle/core.py`; change both together.

## Android app and widget in `android/`

A thin WebView shell around https://sleep.ninosh.us plus a native 3x2 home-screen widget, "Sleep now": wake-up times for 5 and 6 cycles if you go to bed now. A WebView shell is used because a Trusted Web Activity cannot contain a widget. The widget reads the fall-asleep minutes from the web app through the `SleepWheelNative` JavaScript bridge, and `WheelCore.java` mirrors `web/core.js`.

Build (Java only, no dependencies). On NixOS the SDK comes from `android/sdk.nix`, and its `aapt2` replaces the downloaded one that cannot run there:

    nix-build android/sdk.nix -o android/.sdk
    cd android
    SDK=$PWD/.sdk/libexec/android-sdk
    echo "sdk.dir=$SDK" > local.properties
    ANDROID_HOME=$SDK ./gradlew -Pandroid.aapt2FromMavenOverride=$SDK/build-tools/36.0.0/aapt2 assembleDebug

For the Play upload build (`bundleRelease`), set `SLEEPWHEEL_KEYSTORE`, `SLEEPWHEEL_STORE_PASS`, `SLEEPWHEEL_KEY_ALIAS` and `SLEEPWHEEL_KEY_PASS`. The upload key lives outside the repo; losing it means a key-reset request to Play.

## License

[PolyForm Noncommercial 1.0.0](LICENSE): free for personal use, study, research and other noncommercial purposes. Selling it, or using it in a commercial product or service, needs a separate license from the author. This is source-available, not an OSI open-source license.
