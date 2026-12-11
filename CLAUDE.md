# Metanomicon

A self-modifying game (after Suber's Nomic) in which every rule, including the
engine, is a Scheme program players can amend. The full design is in
`Metanomicon Design Document.md`; read it before changing anything.

## Status (Dec 10, 2026)

- **Phase 1, the language: done.** A Scheme interpreter written in Scheme with
  fuel and memory limits; 84 tests.
- **Phase 2, the game for humans: done.** Engine rules, host, JSON Lines
  protocol, Python terminal client; 46 game tests, 22 client tests.
- **Phase 3, AI players: in progress.** `agent:CHARACTER` seats built on
  Microsoft Agent Framework (`agent-framework-core` and
  `agent-framework-anthropic`, pinned; never the `agent-framework`
  meta-package, which pulls in MCP, DevUI and ~20 integrations). Two live
  three-agent games played on Claude Sonnet 5.5 (`games/ai-game1`, 10 turns;
  `games/ai-game2`, Ada won on turn 25).
- **Added Dec 10 for the next run:** private messages between seats (an
  engine phase after each proposal), a fourth character `player` who only
  wants to win. The user kept the standard constitution.
- **Prose Nomic (Dec 10):** a control experiment, ordinary Nomic with rules
  in English, run by a Clerk model (Opus 5.5) instead of the Scheme engine.
  `client/src/metanomicon/prose/`, `game/prose/`. Tested with a fake model
  a two-turn demo with the real Clerk, and one four-turn AI game
  (`games/prose1`: Bob and Cy shared the win, about $4.20).
- **ai-game3 (Dec 10):** four seats, no messages, stopped after turn 10
  (resumable): one bill of ten passed, scores 5/5/4/5. The agents were
  too predictable, so the characters were rewritten (goal and temperament
  only, no favourite moves, open private goals) and seats can now name
  their own model (`agent:lawyer@claude-opus-5-5`).
- **Was next:** a four-seat game (`dee=agent:player`) with `--tool-calls 4`.
  Then the Foundry client factory and a seat configuration file.
- First commit made Dec 10, 2026, on main. Commit only when the user asks.

## Layout

```
src/metanomicon/   Scheme libraries (R7RS, run on Chibi-Scheme)
  values.sld       opaque records: closures, primitives, continuations, macros, signals
  reader.sld       the game language's own reader (exact numbers only, no datum labels)
  printer.sld      iterative printer for game values
  pretty.sld       pretty-printer, host only (game code cannot call it)
  kernel.sld       the CPS evaluator: special forms, primitives, budgets
  prelude.sld      loads prelude/prelude.scm into a standard environment
  game.sld         pure game core: initial state, run-step, simulate, run-scheme, recovery
  driver.sld       step loop logic: rollback, crises, engine fallback (no input or output)
  json.sld         JSON reader and writer for the protocol
prelude/prelude.scm    standard procedures written in the game language
game/initial-rules.scm the starting engine and laws, in the game language
bin/host.scm       the host: JSON Lines on stdin/stdout, saves games, resumes
bin/repl.scm       a REPL for the game language
tests/             kernel-test.scm, game-test.scm (Scheme)
client/            Python client (uv): host.py, seats.py, table.py, cli.py,
                   agents.py (AI seats: tools, notebook, record digest, checks);
                   prose/ (prose Nomic: game state, Clerk, seats, loop); tests/
game/prose/        prose Nomic: initial-rules.md, clerk.md (the Clerk's prompt), preamble.md
characters/        preamble.md and one prompt per character (lawyer, steward, trickster, player)
games/             saved games (gitignored)
```

## Commands

```
make test            all tests (kernel, game, client); takes about a minute
make test-kernel | test-game | test-client
make repl            try the game language by hand
make client-setup    create the client's Python environment (uv sync)
cd client && ./metanomicon new ../games/NAME --seat ada=human --seat bob=human --seat cy=supporter
cd client && ./metanomicon resume ../games/NAME     (seats and options from the game's seats.json)
cd client && ./metanomicon new /tmp/g1 --seat ada=agent:lawyer --seat bob=supporter --seat cy=passer --max-turns 20
cd client && ./metanomicon new ../games/NAME --seat ada=agent:lawyer --seat bob=agent:steward --seat cy=agent:trickster --seat dee=agent:player --tool-calls 4 --max-turns 60
cd client && ./metanomicon prose new ../games/NAME --seat ada=agent:lawyer --seat bob=agent:steward --seat cy=agent:trickster --seat dee=agent:player --tool-calls 4 --max-turns 60
```

`new --no-messages` starts a game with `message-length` 0: no private messages,
the debate follows the proposal directly.
Seat kinds: `human`, `passer` (passes, votes no), `supporter` (passes, votes yes),
`agent:CHARACTER[@MODEL]` (needs `ANTHROPIC_API_KEY` in the environment or in `.env` at
the root, which is gitignored; options `--model`, `--tool-calls`, `--time-limit`).
`seats.json` in the game folder records each seat's kind, character and model
and the agent options; `resume` uses it unless `--seat` is given (and rewrites it).
An agent's notebook, received messages and log go to `agents/` in the game
folder; every log entry names the seat's model and character. Private notifications (messages between seats) go to `private/SEAT.scm`,
never to `record.scm`, which every agent reads.

## Decisions the user made

- Name: Metanomicon. Blog: *Metamagical Vibes*.
- Three phases, built in order: language, game for humans, game for AI.
- The game (engine, laws, host) is Scheme on Chibi-Scheme. The client and the
  Phase 3 orchestrator are Python, managed with **uv** (never pip or venv
  directly).
- JSON Lines carries only the message envelope; game content travels as Scheme
  text inside strings.
- The engine, not the host, delays amendments to the next turn: vote,
  enactment, scoring and win check all happen in the turn's last step.
- The host saves every step (state and inbox) as a numbered file.
- Rule source in the state is pretty-printed by the host when it changes.
- Debate order: seat order starting after the proposer, ending with the
  proposer, set by the amendable rule `debate-order`.
- A bill must change the game: at least one item, and enacting it must
  change the state (`bill-problem`, Dec 10). This stops allies trading empty
  bills for points; trivial changes (a glossary, an unused variable) still count.
- Only `engine-step` and `accept?` start protected. One majority vote can
  therefore change `winner` or `score`; this is known and was left open.

## Things that will bite you

- **Chibi-Scheme limits.** Host recursion deeper than about 100,000 frames
  kills Chibi uncatchably. `apply` with millions of arguments segfaults.
  `equal?` on long lists is pathologically slow. So host code must never
  recurse over game-sized data, and never use host `apply`, `equal?` or
  `write` on game data: use the iterative helpers in the kernel and printer.
- **Chibi's variadic `+ - * /` are very slow when passed as values.** Wrap
  them in two-argument lambdas (see `add2` and friends in kernel.sld).
- **Game data is immutable** (no `set-car!`, `vector-set!`, `string-set!`), so
  it can never be cyclic. Numbers are exact and capped at 4096 bits. Keep both
  invariants.
- **Memory budget** = data allocated plus 4 units per live continuation frame
  (the `kont` macro tracks depth). Tail calls add no frames.
- **Speed:** about 450k game steps per second; one engine step takes about
  130 ms, mostly rebuilding the prelude and rules.
- **Agent design (decided):** a fresh context per request with a private
  notebook and a digest of `record.scm`, not one long session; replies are raw
  Scheme checked by the game's reader, with one retry. Agent tools use the
  host's `brief` views (no prelude or rule source). Tools are `async` so they
  run on the event loop thread: the host is not thread-safe.
- **Opus refuses "your working".** Asking Claude Opus 5.5 to return its
  reasoning in an output field is refused as reasoning extraction (zero
  output tokens, stop reason `refusal`). The Clerk's log field is `basis`.
- **Structured outputs need strict objects:** every pydantic model sent as a
  response format needs `model_config = ConfigDict(extra="forbid")`, or the
  API rejects nested objects.
- **Imports:** `caddr` and friends need `(scheme cxr)`; `filter` and `any` in
  host code need `(srfi 1)`.
- **Run pytest as `uv run python -m pytest`.** Plain `uv run pytest` can pick up
  another pytest on PATH (Anaconda's here), which lacks the client's packages.
- **Python environment:** if the project ever sits in iCloud Drive, iCloud
  flags dot-folders hidden and Python 3.12+ skips the hidden `.pth` file, so
  `uv run metanomicon` fails. `client/metanomicon` sets `PYTHONPATH` to work
  around it, and pytest uses `pythonpath = ["src"]`.
- `bin/host.scm` refuses `new` on a folder that already holds a game. Never
  test against `games/` (the user's real games); use a scratch directory.

## Working with the user

- Don't use the question dialog tool. Ask in the message: numbered questions,
  lettered options, a marked recommendation, so they can answer like "1a 2b".
