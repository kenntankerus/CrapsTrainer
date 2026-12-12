# Craps Trainer

Practice craps with your own dice: a craps table that settles real bets, a throw tracker that compares
dice sets and positions against fair dice, a webcam that reads the dice, and a stickman who calls the rolls.

## Layout

- **Desktop apps (Windows, Tkinter):** `craps_game.py` (the table), `dice_tracker_v2.py` (the tracker),
  `dice_camera_test.py` (camera tuning), `train_dice_model.py`, `make_voice_pack.py` (ElevenLabs voice packs).
  They keep working; the web app is the way forward.
- **Shared logic (no window code):** `craps_engine.py` (rules, payouts, `run_summary`), `dice_stats.py`
  (seven rates, Small/Tall/All runs, shooter status, dice set and position names), `stickman.py` (every line,
  the voices, `croupier_call`, `stickman_call`), `dice_vision.py` (reading dice; Windows DirectShow or Linux V4L2).
- **Web app:** `web/` (FastAPI + SQLite, `python -m web`). `web/README.md` is the full setup guide and the
  map of its files. Pages are plain JS modules in `web/static/` with no build step.
- **Tests:** `python -m pytest tests` (needs `requirements-web.txt` plus pytest and httpx). GitHub Actions runs
  them on pull requests and on pushes to `main`.

## Conventions

- Comments and docs explain the why, in plain words, matching the existing files. Money is in cents.
- Desktop and web share the logic modules: changing them must keep the Tkinter apps working (they import
  names from `dice_tracker_v2`, e.g. `tracker.VOICES`). Tkinter isn't installed in cloud sessions, so check
  the desktop files with a stub `tkinter` module and compare outputs before and after.
- The repo is public: keep email addresses, keys and tokens out of it. Secrets live only in `.env` on the server.

## Where things stand

- Merged: PR #1 (web app, accounts with emailed sign-in links, guests, table, tracker, camera on the server,
  live updates, Docker + Cloudflare Tunnel setup, CI) and PR #2 (voice engines: packs > ElevenLabs > Kokoro >
  edge-tts > browser; personal calls; the browser sound mix and crowd reactions).
- **Live at https://craps.kbmoto.net.** The server is the old Dell Inspiron 15-3567, now Ubuntu Server (booting
  in Legacy BIOS mode, Secure Boot off; Dell's Auto OS Recovery is turned off) running the app with
  `docker compose` from `/srv/crapstrainer` (since 2026-12-12; a clone of `main` holding the live `.env` and `data/`,
  like GGScheduler's copies in `/srv/ggscheduler`), behind a Cloudflare Tunnel (route `craps.kbmoto.net` -> `http://web:8000`).
  `.env` there holds the Resend SMTP key, the Turnstile keys and the tunnel token. Sign-in emails work.
- **The server is on the owner's Tailscale** as `kbmoto-server` (key expiry off, so it stays signed in), added
  2026-11-05. `ssh kenn@kbmoto-server` works from the owner's machines on the tailnet (the dev laptop, and the work
  laptop `kbspark`) wherever they are, the same as `kenn@192.168.1.185` on the home network. Tailscale SSH is off:
  it's ordinary SSH, and each machine needs its key in the server's `~/.ssh/authorized_keys`.
- The Tkinter apps were confirmed to still run on Windows after the shared-logic refactor, before the wipe.
- The desktop history is imported into the owner's account: 424 throws, the craps game's saved table and 716 dice
  pictures. Tested on Android and on a PC.
- Sign-in links can be opened on any device: the page that asked shows a 4-digit code and waits, and the link's page
  offers to sign that device in (or this one instead). Tested working: laptop asks, phone approves.
- Scripts and styles are sent `no-cache`, and Cloudflare's Browser Cache TTL is set to **Respect Existing Headers**
  (its 4-hour default kept old copies of `app.js` in browsers, which broke the new sign-in). Leave it that way.
- The table has a **Virtual roll** button: the server throws random dice that settle bets but are stored with
  source `virtual`, which the tracker, the stats, the throw counts and the export leave out.
- When the camera starts, dice already on the table are taken as the starting picture, not a throw.
- **Shared game** (branch `shared-game`): players ticked *In the game* (`players.seated`) all bet on one shooter
  (`players.shooting`). A roll posted for any seat is the shooter's throw and settles every seat; the shooter's
  table carries the point, the hand and Small/Tall/All (`GAME_FIELDS`), copied onto the others (`sync_game`). Each
  other seat gets a `rider` row (left out by `REAL`, like `virtual`) linked by `throws.shot`, so Undo and Fix last
  change everyone together (refused once someone has rolled since). Seven out passes the dice round the seats.
  A player with a line bet on a different point of their own can't join until that hand is over.
- **Dice sets.** A hold is "face up - face toward you" for each die, and every throw logs its hold:
  `Straight Sixes 6-5` (both dice alike), `3-V L3-5 R3-6`, `Hardway 3-2`, `Custom L5-1 R5-1`. The web app's hold
  picker lists the holds that are the chosen set (`SET_HOLDS` in `dice_stats.py`); Custom picks each die. The owner
  asked for this knowing it may get busy in the tracker, and may simplify it later.
  - The owner's holds (`NAMED_HOLDS`): 3-V L3-5 R3-6, 3-A L3-1 R3-5, 2-V L2-6 R2-3, 2-A L2-4 R2-1, Straight Sixes
    6-2 on both, Parallel Sixes 6-3 on both, Cross-Sixes L6-2 R6-3 and L6-2 R6-4 and both swapped. The same hold
    with the dice turning the other way is the same set (`same_set`: same top pair, the same pairs in either order),
    so each set has two holds and Cross-Sixes eight. Swapping the dice is a different hold, and for V and A sets a
    different set (2-V swapped is 2-A), so it is never matched. Hardway is both dice alike with 2, 3, 4, 5 rolling
    (8 holds); All Sevens is every rolling pair adding up to 7 (24). No hold is in two sets.
  - Axis was dropped: it's All Sevens. `L5-1 R5-1` rolls Straight Sixes' pairs with fives on top; the owner
    wants it kept Custom.
  - `set_name` logs a Custom hold that is a set under that set's name, on the server, for every way a throw comes in.
  - Relabelled in the server's database (backup from before: `data/craps-before-relabel-20261101.db`) and
    `dice_throws.csv`: old "Hardway 6-2" / "6-5" are `Straight Sixes 6-2` / `6-5`, "Hardway 5-1" is
    `Custom L5-1 R5-1`, "Parallel" is Parallel Sixes. Older 3-V, All Sevens, Cross-Sixes and Parallel Sixes throws
    have no hold recorded.
  - The desktop apps get the set names and the 8 Hardway holds, but no hold picker for the other sets.
- **The camera is the device's** (PR #10, live; confirmed opening the table laptop's webcam): *Start camera* opens the camera of whatever the page is
  on with the browser's `getUserMedia` (needs https or localhost) and draws it, turned by *Turn* (kept per camera on
  that device), in the floating Camera panel. The page no longer starts the server's webcam or has its Tune window.
- **The page's camera reads the dice** (for `CRAPS_CAMERA_USERS`): *Start camera* also starts the server's reader
  (`/api/camera/start` with `from_page`), and the page POSTs its picture, turned by *Turn*, full size JPEG, to
  `/api/camera/picture` up to 10 a second, one at a time. `PagePictures` in `web/camera.py` stands in for the webcam;
  the server's `rotate` is skipped (`turn_pictures=False`), so the Brio's picture must be turned on the page (back
  wall at the top). The page sets the camera's controls from `white_balance` and `page_camera` (Brio in Chrome on
  Windows: exposureTime 312.5 + exposureCompensation 110, which is the gain there, and focus 15; automatic
  exposure burned the dice white, and without the gain the same exposure came out black one time, right the next). `roi` now ends at 1530: the
  Windows laptop's lit screen at the near end read as dice. 10 s with no picture stops the
  reader; the page restarts it on a 410. Tested with headless Windows Chrome fed a video of drawn dice
  (`--use-file-for-fake-video-capture`, driven over its debugging port from Windows Python). **Works on the Brio**
  (PRs #13-#15, live): 34 of 34 throws read right on 2026-11-04 with both dice on the felt, none fixed by hand.
  The picture shows the reader's boxes (green read, yellow "?") and `roi` from each picture's answer, and *Mask*
  shows `/api/camera/mask.jpg` (`dice_mask`: what could be a die).
- **Users tune their own cameras** (PRs #18-#21): settings per account and camera (`camera_profiles`, the camera
  as the browser names it; none saved = `data/dice_settings.json`, the owner's Brio), the *Settings* JSON window,
  *Set up* (`web/camera_setup.py`: exposure by gain for the felt's brightness, the felt, the search area leaving
  out the laptop and die-like spots, then two dice: colour, wrapping round red; size; pips; both must read), and
  evening out each picture to the measured felt (`Evener`) for cameras the browser can't set. The reader takes the
  settings of the camera reading (`dv.apply_settings`; one reader at a time); setup measures with `using()`. Tested
  on drawn tables, real Brio pictures and a test video in headless Chrome. Run on the Brio 2026-11-13 (below).
  The 4 unclear pictures that night (something read as a die at the back wall, all within a minute) were likely
  the cat on the box: nothing to tune unless it comes back.
  The Brio's controls can be read and tried from this laptop: headless Windows Chrome (`--remote-debugging-port`,
  `--use-fake-ui-for-media-stream`) on https://craps.kbmoto.net, `getCapabilities` / `applyConstraints`.
  The server's `.env` must not hand the container a camera device (`COMPOSE_FILE` with
  `docker-compose.camera.yml`): the camera belongs to the page, and a missing device stops the container starting.
- **The Brio set up on the table laptop (2026-11-13, PRs #27-#30).** The Brio is plugged into the server laptop
  and read through the kiosk Brave page (restarting Brave stops the camera: tap *Start camera*). Brave offers it
  only `exposureTime` (3-2047) and `brightness`, no `exposureCompensation`, so setup can't set a gain: it settled
  on exposureTime 978 (setup searches only up to 1000; dice moving through ~1/10 s blur, but reads wait for still
  dice). Under the room lamp alone the felt came out at 16 of 255: an LED strip round the rim now lights it, 101 at
  the far end fading to 50 at the near end. Setup now: judges "too dark" against the picture's own felt; evens
  out a colour the felt hardly has (dark red felt has no blue or green) by the brightest colour's gain; looks for
  the felt in the evened picture as it comes out evened; and measures `felt_val_low` (dice_vision `FELT_VAL_LOW`,
  how dark felt may be for the ringed-by-felt test that finds see-through dice) at 75% of the darker felt, 40
  there, never above 60 (48 let dark felt patches count as dice). On 19 unread throws both dice were then found in
  16, not 4. The setup's latest pictures and answers are kept in `data/setup-{empty,dice}.{jpg,json}` (with the
  browser's camera controls), and the reader's unread throws in `data/unclear_frames/`. Under these LEDs the dice
  measure hues 72-127, outside the model's, so setup turned `use_model` off: reads are by pips alone.
  **Still wrong:** a 4 near the near end read as 2 (`unclear_frames/20261113-035532.png`: the pip at the die's
  edge isn't found; growing the outline didn't help and broke another), and a 5 as 2 (`-035748`). The pip finder
  for see-through dice is next.
- `tests/test_camera.py::test_unclear_read_goes_with_typed_dice` fails outside UTC (the dev laptop); CI runs in UTC.
- **The server's camera reader**, as tuned (the page's pictures use the same settings, but `rotate`): the Brio (by its `/dev/v4l/by-id` name in
  `CRAPS_CAMERA_DEVICE`), turned a quarter turn on its
  mount so the picture's long side runs along the table. Tuned in the server's `data/dice_settings.json`: `rotate` 270
  (turns the picture back: back wall at the top, the shooter's end at the bottom), `white_balance` 4000 (automatic
  white balance turned the dice yellow once the red felt filled the picture), exposure 400 + gain 70 (~14 pictures a
  second), `roi` [0, 80, 1080, 1700] in the turned picture (both side walls and the back wall in, down to the laptop at
  the near end; the camera has to be that high for the table's width to fit). Glare: a light above (it can't be
  moved) bleaches dice in the middle of the table to beige; `felt_hue` 172 finds them as die-sized spots ringed by
  felt, and their pips still read. Sun through the window shade lands on the felt in die-sized spots; they count as felt
  (pinker and paler, where the bleached die goes orange). `hue_high` is 92: a bluish strip by the laptop at 100 read as a die. Dice at the far end are seen at a
  slant and show a side face too: the reader takes the most pips farthest from `nadir` [540, 1020] that make a
  face, and `tilt` 0.025 trims a die to its top for the two-dice test. On the 24 unread pictures of two runs:
  9 read right without this, 15 with. At night (a lamp) the dice look nearly black and are found as not-felt
  spots, not by green. Still missed: dice pressed against a side wall (at night neither green nor ringed by felt). The dice model is trained on the
  server (780 pictures, 99% right when sure). Movement is checked against the picture 0.25 s earlier
  (`MOTION_SPAN`): at 14 a second a slow slide looked still and a moving die got read. Runs before turning it:
  10 of 15 read right, then 29 of 35 (the misses were dice out of the picture, or cut off at a wall).
- The camera keeps running on the server after the page is closed: stop it first, or restart the app.
- **Table tab layout** (on a computer screen it fits the window, no scrolling): settings bar with the camera buttons;
  a row of dice card (46px dice), Last roll (Fix last / Undo / Virtual roll and the message line on its heading's
  line, what got paid under them) and the bankroll tile; then the layout, which stretches to fill its tile (boxes
  grow, writing keeps its size; chips are placed by each box's own shape), with Rolls (270px) beside it; then a
  one-row chip tray across the full width. The camera picture floats in a panel dragged by its title.
- **Tracker tab layout** (the owner's sketch): the whole window's width (the table keeps to 1500px). Left column: the
  dice card beside Last throw, then Small / Tall / All beside Recent throws; right column: the Totals chart over
  the Compared-by table. Under 1600px the columns stack (the pairs stay side by side), under 760px it's one column.
  `setTab` moves the dice card between the table's row and the tracker (`#tracker-dice`).
- Seeing a page without the server: on the dev laptop (WSL, no Linux browser libraries) run the app on a throwaway
  data folder and screenshot it with the Windows Chrome (`chrome.exe --headless --screenshot --timeout=8000`,
  its own `--user-data-dir`). A server restarted on the same port isn't reached from Windows: use a new port.
- **Help and feedback in the menu:** *How it works* (the app's summary and instructions) opens once on an account's
  first visit (setting `welcomed`) and stays in the menu; the sign-in page links to it. *Request a feature* and
  *Report a bug* are kept in the `feedback` table and emailed to `CRAPS_FEEDBACK_EMAIL` (empty: the first
  `CRAPS_CAMERA_USERS` address) with the sender as Reply-To; a bug report adds the browser, screen and tab.
- **Room noise is off for now** (`ROOM_NOISE = false` in `app.js`, which also hides its switch and slider). The
  owner asked for it; crowd reactions still play.
- Deploying: `git pull && docker compose up -d --build` in `/srv/crapstrainer`. `~/src/CrapsTrainer` is the clone
  to edit in: it has no `.env` or `data/`, so it can never be the live copy. The nightly backup crontab lines `cd` to
  `/srv/crapstrainer`.
- Testing changes: `python -m web` from the editing clone listens on `127.0.0.1:8001` and serves `web/static`
  straight from the files; reach it from the dev laptop with `ssh -N -L 8001:127.0.0.1:8001 kenn@192.168.1.185`.
- Never tried for real yet: edge-tts, ElevenLabs and Kokoro.

## Next up

0. **Before telling people about the site** (the owner's to do; the rest of that review is done):
   - A Cloudflare rate-limiting rule on `/api/` (the free plan has one), e.g. 100 requests per 10 s per address,
     leaving out `/api/camera/` (the page sends up to 10 pictures a second). Nothing else limits a signed-in
     script posting rolls, which would grow the database on the laptop.
   - The table laptop: logs in by itself, Terminal pinned, and `kenn` is in the `docker` group (as good as root,
     and `.env` holds the keys). Kiosk mode is back on (item 3); before guests are around, unpin Terminal.
   - SSH: `PasswordAuthentication no` for everyone (it's only set for `habackup`, so `kenn` can still log in with a
     password). It's reachable on the home network and over Tailscale, not from the open internet. Put it in
     `/etc/ssh/sshd_config.d/10-no-passwords.conf`: sshd takes the first value it reads, so the file has to sort
     before `60-habackup.conf`. Check `sudo ufw status` while at it.

1. **Voices:** the owner will send which ElevenLabs voice ID goes with which character, for
   `CRAPS_ELEVENLABS_VOICES` in `.env`.
   **Master (Yoda-ish)** is a friend's Yoda impression, cloned in ElevenLabs (Instant Voice Clone) from a
   script of his lines; its ID goes in the same setting. Without it, edge-tts (Guy, slowed and pitched up) or Kokoro reads.
2. **Finish the server** (`web/README.md`): fetch the free voice
   (`docker compose exec web python -m web.get_voices`, then `--prepare`), record room and crowd sounds
   (`python -m web.make_sounds`, needs the ElevenLabs key), and add the backup crontab lines.
3. **The server is the table's screen** (it's the touch-screen laptop at the table): `ubuntu-desktop-minimal`,
   automatic login, and `~/.config/autostart/craps-kiosk.desktop` runs `~/.local/bin/craps-kiosk` (screen blanking,
   locking and sleep off, then Brave with `--kiosk` on https://craps.kbmoto.net; Firefox if Brave isn't there).
   Brave because it lets the page set the camera's controls; its camera permission for the site comes from
   `/etc/brave/policies/managed/craps-kiosk.json`. **Kiosk mode is on** (turned back on 2026-11-13). To get the
   desktop back for a while, drop `--kiosk` from that script and log out and in, or use Ctrl+Alt+F3 for a console.
   To start it again without logging out: close Brave, then `systemd-run --user --collect ~/.local/bin/craps-kiosk`
   (a Brave opened by hand isn't in kiosk mode). Terminal is still pinned to the dock.
