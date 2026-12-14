# Metanomicon

AI agents playing Nomic (after Suber) two ways, as peer games:
**Code Nomic**, where every rule, including the engine, is a Scheme program
players can amend, and **Prose Nomic**, ordinary Nomic with rules in English
run by a Clerk model. Metanomicon is the project around both. The full design
is in `docs/Metanomicon Design Document.md`; read it before changing anything.

## Status (Dec 10, 2026)

- **Phase 1, the language: done.** A Scheme interpreter written in Scheme with
  fuel and memory limits; 84 tests.
- **Phase 2, the game for humans: done.** Engine rules, host, JSON Lines
  protocol, Python terminal client; 46 game tests, 22 client tests.
- **Phase 3, AI players: in progress.** `agent:CHARACTER` seats built on
  Microsoft Agent Framework (`agent-framework-core` and
  `agent-framework-anthropic`, pinned, and the optional extra
  `agent-framework-foundry`; never the `agent-framework`
  meta-package, which pulls in MCP, DevUI and ~20 integrations). Two live
  three-agent games played on Claude Sonnet 5.5 (`games/ai-game1`, 10 turns;
  `games/ai-game2`, Ada won on turn 25).
- **Added Dec 10 for the next run:** private messages between seats (an
  engine phase after each proposal), a fourth character `player` who only
  wants to win. The user kept the standard constitution.
- **Prose Nomic (Dec 10):** a control experiment, ordinary Nomic with rules
  in English, run by a Clerk model (Opus 5.5) instead of the Scheme engine.
  `src/metanomicon/prose_nomic/`, `prose-nomic/`. Tested with a fake model
  a two-turn demo with the real Clerk, and one four-turn AI game
  (`games/prose1`: Bob and Cy shared the win, about $4.20).
- **ai-game3 (Dec 10):** four seats, no messages, stopped after turn 10
  (resumable): one bill of ten passed, scores 5/5/4/5. The agents were
  too predictable, so the characters were rewritten (goal and temperament
  only, no favourite moves, open private goals) and seats can now name
  their own model (`agent:lawyer@claude-opus-5-5`).
- **Model providers (Dec 15):** `common/models.py` is a provider registry;
  models are `PROVIDER/MODEL` (bare `claude-...` = Anthropic), aliases,
  endpoints and default models in a local `models.toml` (gitignored; see
  `models.example.toml`). Built in: `anthropic`, `foundry` (Claude via
  `AnthropicFoundryClient`, keeps caching; others via `FoundryChatClient`,
  `az login`). `agent-framework-foundry` is an optional extra
  (`uv sync --extra foundry`). Foundry not yet tried on a live project.
  Code Nomic's seat now uses `run_structured` too (log event `answer`, not
  `reply`; it also gets the retry-without-tools on `content_filter`).
- **Reorganised (Dec 11):** the two games are peers, `code-nomic/` and
  `prose-nomic/`, each with its own rules, `prompts/guide.md` and
  `prompts/characters/` (not shared between games; the five both have start
  identical). One Python package at the root with `common/`, `code_nomic/`,
  `prose_nomic/`; commands `metanomicon code …` and `metanomicon prose …`.
- First commit made Dec 10, 2026, on main. Commit only when the user asks.

## Layout

```
code-nomic/            CODE NOMIC: everything except its Python
  lib/metanomicon/     Scheme libraries (R7RS, run on Chibi-Scheme)
    values.sld         opaque records: closures, primitives, continuations, macros, signals
    reader.sld         the game language's own reader (exact numbers only, no datum labels)
    printer.sld        iterative printer for game values
    pretty.sld         pretty-printer, host only (game code cannot call it)
    kernel.sld         the CPS evaluator: special forms, primitives, budgets
    prelude.sld        loads prelude.scm into a standard environment
    game.sld           pure game core: initial state, run-step, simulate, run-scheme, recovery
    driver.sld         step loop logic: rollback, crises, engine fallback (no input or output)
    json.sld           JSON reader and writer for the protocol
  prelude.scm          standard procedures written in the game language
  initial-rules.scm    the starting engine and laws, in the game language
  bin/host.scm         the host: JSON Lines on stdin/stdout, saves games, resumes
  bin/repl.scm         a REPL for the game language
  tests/               kernel-test.scm, game-test.scm (Scheme)
  prompts/guide.md     the agents' manual (system prompt = guide + character)
  prompts/characters/  lawyer, steward, trickster, player, trickster-player,
                       tinkerer, tinkerer-player, hacker, zen-master
prose-nomic/           PROSE NOMIC: everything except its Python
  initial-rules.md     the starting rules
  rulesets/            other starting rules: suber.md (Suber's 1982 rules, unchanged)
  prompts/guide.md     the agents' manual
  prompts/clerk.md     the Clerk's prompt
  prompts/characters/  lawyer, steward, trickster, player, trickster-player, comedian, designer, zen-master,
                       logician
src/metanomicon/       the Python (uv), one package
  cli.py               metanomicon code new|resume, metanomicon prose new|resume
  common/              paths, models (providers: PROVIDER/MODEL, models.toml),
                       llm (AgentConfig, make_client, run_structured, clip),
                       prompts (guide + character), memory (notebook, messages, log)
  code_nomic/          host.py, seats.py, table.py, agents.py (AI seats: tools, record digest, checks)
  prose_nomic/         game state, Clerk, seats, loop
tests/                 Python tests: common/, code_nomic/, prose_nomic/, test_cli.py;
                       fake_model.py (a scripted model client)
docs/                  the design document
games/                 saved games (gitignored)
```

## Commands

```
make test            all tests (kernel, game, Python); takes about a minute
make test-kernel | test-game | test-python
make repl            try Code Nomic's language by hand
make setup           create the Python environment (uv sync)
./metanomicon code new games/NAME --seat ada=human --seat bob=human --seat cy=supporter
./metanomicon code resume games/NAME     (seats and options from the game's seats.json)
./metanomicon code new /tmp/g1 --seat ada=agent:lawyer --seat bob=supporter --seat cy=passer --max-turns 20
./metanomicon code new games/NAME --seat ada=agent:lawyer --seat bob=agent:steward --seat cy=agent:trickster --seat dee=agent:player --tool-calls 4 --max-turns 60
./metanomicon prose new games/NAME --seat ada=agent:lawyer --seat bob=agent:steward --seat cy=agent:trickster --seat dee=agent:player --tool-calls 4 --max-turns 60
```

`new --rules NAME|PATH` (both games) picks the starting rules: `standard` is the
game's `initial-rules` file, a name is `rulesets/NAME.md|.scm`, else a path; it is
saved as `rules` in `seats.json`. A Prose ruleset is numbered paragraphs (`101.` or
`**101.**`); a rule runs until the next rule, heading or `---`; 201+ start mutable.
The Clerk's authority comes from the rules (Dec 12, as Suber designed): if a rule
makes the Clerk apply the rules (standard rule 110) it reads unclear rules itself;
if no rule mentions it (Suber) it is only a scribe and, when an unclear rule matters,
asks the current player for a `reading` (a public request kind) and the others to
accept or dispute; disputes go to the rules' Judge.
A Clerk rule change may carry `new_number` (amend, transmute) for rules that renumber
changed rules, as Suber's 108 does.
The Clerk gets dice throws when the rules mention a die, and nothing in the program
assumes rule 105's delayed effect any more.
`code new --no-messages` starts a game with `message-length` 0: no private messages,
the debate follows the proposal directly.
Seat kinds: `human`, `passer` (passes, votes no), `supporter` (passes, votes yes),
`agent:CHARACTER[@MODEL]` (MODEL is `PROVIDER/MODEL` or an alias from `models.toml`;
keys such as `ANTHROPIC_API_KEY` go in the environment or in `.env` at the root, which is
gitignored; options `--model`, `--tool-calls`, `--time-limit`). The CLI checks every
model's setup (`missing_setup`) before a game starts. Prompt caching is sent only when
`AgentConfig.caching()` says the provider has it. Tests point `METANOMICON_MODELS` at an
empty file (`tests/conftest.py`), so a developer's `models.toml` never affects them.
`seats.json` in the game folder records each seat's kind, character and model
and the agent options; `resume` uses it unless `--seat` is given (and rewrites it).
An agent's notebook, received messages and log go to `agents/` in the game
folder; every log entry names the seat's model and character. Private notifications (messages between seats) go to `private/SEAT.scm`,
never to `record.scm`, which every agent reads.

## Decisions the user made

- Name: Metanomicon (the project). The games: Code Nomic and Prose Nomic,
  folders `code-nomic/` and `prose-nomic/`. Blog: *Cortically Magnified*;
  the post about this repository is https://www.hhyu.org/posts/2026_12_12_nomic/
  (linked from the README).
- Characters are not shared between the games: each has its own folder.
- Three phases, built in order: language, game for humans, game for AI.
- Code Nomic's game (engine, laws, host) is Scheme on Chibi-Scheme. Everything
  else (its client, Prose Nomic, the agents) is Python, managed with **uv** (never pip or venv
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
- **Opus declines when offered tools.** Claude Opus 5.5 often stops with
  `content_filter` (empty or cut-off JSON) when a request offers tools,
  and answers the same prompt without them (prose7: Ada and Bob lost 4
  answers). `run_structured` retries such an answer afresh without tools,
  and every log entry records the finish reason.
- **Account errors stop the game.** A seat or Clerk request that fails for any
  reason normally becomes the default answer (pass, against, ...). But an error
  that says the account cannot make requests (no credit, bad key, no permission:
  `is_account_error` in `common/llm.py`) raises `ServiceUnavailable` instead; the
  CLI stops and the open request is asked again on resume (prose11 ran out of
  credit and recorded a "pass" ada never made).
- **Structured outputs need strict objects:** every pydantic model sent as a
  response format needs `model_config = ConfigDict(extra="forbid")`, or the
  API rejects nested objects.
- **Imports:** `caddr` and friends need `(scheme cxr)`; `filter` and `any` in
  host code need `(srfi 1)`.
- **Run pytest as `uv run python -m pytest`.** Plain `uv run pytest` can pick up
  another pytest on PATH (Anaconda's here), which lacks the project's packages.
- **Python environment:** if the project ever sits in iCloud Drive, iCloud
  flags dot-folders hidden and Python 3.12+ skips the hidden `.pth` file, so
  `uv run metanomicon` fails. The `./metanomicon` launcher sets `PYTHONPATH` to
  work around it, and pytest uses `pythonpath = ["src", "tests"]`.
- **Code Nomic's Scheme runs from `code-nomic/`** (`chibi-scheme -I lib`); the
  host finds `prelude.scm` and `initial-rules.scm` through `CODE_NOMIC_HOME`,
  which the Python sets. `METANOMICON_HOME` (optional) is the repository root.
- `code-nomic/bin/host.scm` refuses `new` on a folder that already holds a game. Never
  test against `games/` (the user's real games); use a scratch directory.

## Working with the user

- Don't use the question dialog tool. Ask in the message: numbered questions,
  lettered options, a marked recommendation, so they can answer like "1a 2b".
