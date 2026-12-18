# Testing the two-player API merge (branch `merge-two-player-api`)

This branch puts the on-device games (Tron, Flappy Bird, Tetris, Blackjack
fixes) on top of upstream's `P1_` / `P2_` key API, and adds deployment safety
for the remotely-deployed console. Static checks and headless unit checks were
done; **everything below needs a person at the hardware**, because it depends
on the real controllers, antimicrox, audio and the display.

## What changed

- **One key API.** Games read `RETRO_KEY_P1_*` / `RETRO_KEY_P2_*` environment
  variables (injected by `game_manager.run_game`). The old unprefixed
  `RETRO_KEY_UP`/`RETRO_KEY_A`... and the local `P2_KEY_MAPPING` are gone.
  Arrow keys are no longer accepted by Beast, Snake, Tetris, Flappy or Tron
  (they came from the old mapping); the joystick sends WASD.
- **Games ported:** Tetris, Tron, Flappy, Blackjack (H button quits).
- **Console fixes carried over:** input flushed after a game exits (no
  auto-relaunch), game list sorted by name with the played game re-selected,
  theme song plays once.
- **P2 controller** `uniqueID` (`0300457e7900000006000000100100001218`) is set
  in `config/gamecontroller_p2.amgp`, and `antimicrox.service` loads both
  profiles. The old local `gamecontroller2.amgp` is dropped.
- **Deploy safety:** startup uses `git fetch` + `git merge --ff-only` (never a
  merge); `config/start.sh` rolls back to the last stable commit if a pulled
  commit crashes the console within 60 s; the service restarts with a capped
  backoff instead of every 2 s.

## Before you start

1. Merge/deploy only when you can be at the console. Installed systemd units
   are *copies* in `~/.config/systemd/user/`, so after the code is in
   `/opt/retro-console` run:
   ```bash
   cp config/systemd/*.service ~/.config/systemd/user/
   systemctl --user daemon-reload
   systemctl --user restart antimicrox retro-console
   ```
2. Keep a way back: branch `backup-pre-merge-20261218` on the device holds the
   exact pre-merge state (`git checkout backup-pre-merge-20261218`).
3. The deploy key on the repo is read-only, which is all the device needs.

## Checklist

Mark each item. "P1"/"P2" = the two physical joysticks/button panels.

### Controllers (antimicrox)
- [ ] `systemctl --user status antimicrox` is active and lists both profiles.
- [ ] P1 joystick: up/down/left/right move the menu (w/s/a/d).
- [ ] P2 joystick moves the menu too (8/2/4/6) — menus accept either player.
- [ ] P1 button A (red, row 1) selects; row-2 H (blue) = quit where used.
- [ ] If P2 does nothing: the P2 controller `uniqueID` may differ on the
      other unit. Run antimicrox, open the device info panel, compare with
      `config/gamecontroller_p2.amgp`.

### Console
- [ ] Splash plays the theme **once**, then waits for a key.
- [ ] Game list is alphabetical; all 8 games appear (Beast, Blackjack,
      Flappy, Fruit Catcher, Snake, Tetris, Tron + any others).
- [ ] After playing a game, you return to the **same game** in the list and
      the game does not auto-relaunch.
- [ ] High-score entry still works (finish a game with a qualifying score).

### Each game (P1 unless noted)
- [ ] **Beast:** joystick pushes blocks.
- [ ] **Snake:** joystick steers.
- [ ] **Fruit Catcher:** left/right moves the catcher (it uses `P1_LEFT/RIGHT`).
- [ ] **Blackjack:** left/right selects, A confirms, **H quits**.
- [ ] **Tetris:** left/right move, up = rotate, down = soft drop, A hard drop,
      B hold, C rotate. (Tetris quits only on game over / `q`; there is no H
      quit — decide if you want one.)
- [ ] **Flappy:** joystick up **or** A flaps.
- [ ] **Tron, two players:** P1 steers with the joystick, P2 steers with its
      own joystick; each controls only their own bike; a crash ends the game
      and the right winner is recorded.

### Reliability (do these last; they change the device)
- [ ] Offline: unplug network, restart the console. It should log
      `Git fetch failed` and still start.
- [ ] Diverged: `git commit --allow-empty -m test` on the device, restart.
      It should log `Git pull failed (not fast-forward?)`, not merge, and
      still start. Then `git reset --hard origin/<branch>` to undo.
- [ ] Rollback (optional, use a scratch clone or be ready to recover): push a
      commit that makes `retro-console` exit immediately; on restart the
      console should print `rolling back to ...`, set `retro.badcommit`, and
      come back up on the previous commit. To clear after fixing upstream:
      `git config --unset retro.badcommit`.
- [ ] `systemctl --user show retro-console -p RestartUSec` shows the 5 s
      backoff, and a crash loop slows down instead of spinning.

## Known gaps / things I could not verify

- No test suite exists; checks run were `py_compile`, a grep for leftover old
  key names, and headless unit checks of Tron's key handling, the ff-only pull
  and the rollback script in throwaway git repos.
- Tetris, Flappy and Blackjack key handling was changed by inspection only.
- `games/fruit-catcher/` contains old stray files (`snake.py`, `nav.py`,
  `tetris/`, ...) from upstream that still reference arrow keys; they are not
  part of the `play` entry point and were left alone.
- The rollback only protects against crashes within 60 s of start, not logic
  bugs inside a game.
