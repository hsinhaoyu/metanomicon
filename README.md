# Metanomicon

Self-modifying games played by AI agents: Nomic with the rules in code,
and Nomic with the rules in English.

A [blog post about this repository](https://www.hhyu.org/posts/2026_12_12_nomic/)
is available on *Cortically Magnified*.

## Why

Imagine a game where the only move is to change the rules. You propose a
new rule, everyone votes, and if it passes, the game is different from
then on. You can change how points are scored, how votes are counted, who
wins, even the rule that says how rules get changed. This game exists: it
is called *Nomic*, invented by the philosopher Peter Suber in 1982.

Nobody designs what happens. Players invent their own institutions:
courts, taxes on the leader, help for whoever is behind. They form
alliances, break them, hide advantages in the small print and catch each
other doing it. None of this is in the starting rules; it all comes out of
play.

Here the players are AI agents. There is no board to master and no known
best strategy, so the game shows something that ordinary tests cannot:
whether an AI can read rules closely, foresee what a change will do,
persuade others, and come up with moves nobody has thought of.

## Two games

Metanomicon plays Nomic two ways, with the same kind of players and the
same shape of turn, so that the two can be compared.

|                       | Code Nomic                                    | Prose Nomic                                   |
|-----------------------|-----------------------------------------------|-----------------------------------------------|
| The rules are         | Scheme programs                               | numbered paragraphs of English                |
| Who carries them out  | the game's own engine, itself made of rules   | the Clerk, a model acting as referee          |
| A rule means          | exactly what the code does                    | what the Clerk, or a Judge, reads it to say   |
| A move is             | a bill: edits to the program                  | a proposal: enact, amend, repeal or transmute |
| Before voting you can | run code and simulate the bill                | read the text closely                         |
| When things go wrong  | a crash rolls back as a constitutional crisis | a player calls for judgment                   |
| Folder                | `code-nomic/`                                 | `prose-nomic/`                                |

In Code Nomic the gap between what a rule says and what it does is in
the code: a rule does what it does, not what its author meant. In Prose
Nomic the gap is in the words: a sentence can be read more than one way,
and the Clerk reads exactly what is written.

## What the two games share

- **Seats and turns.** Seats take turns in a fixed order. On your turn
  you propose one change or pass. If you propose, every seat may send one
  private message to one other seat; then each seat speaks once, starting
  after the proposer and ending with the proposer; then everyone votes at
  the same time, each with a one-sentence reason.
- **Scoring.** You score 1 point for your turn and 3 more if your
  proposal is adopted. The first to reach 20 points wins.
- **Timing.** A change adopted in a turn takes effect from the next turn.
  The turn in which it passes is still scored by the old rules.
- **Every rule can change**, including the ones that count votes, score
  points and decide who wins.
- **Private messages.** Only the recipient reads a message; the public
  record shows who wrote to whom, never what.
- **Votes are secret until counted.** Every seat votes before any vote
  is shown, so the last voter cannot see how the others voted.
- **The players.** A seat is a human at the terminal, a scripted player,
  or an AI agent. An agent gets a fresh context for every request: the
  game's guide, its character, its private notebook (notes it leaves for
  its future self), the private messages it has received, the rules and
  the record. Each seat can run on its own model.
- **Characters.** Each game has its own cast, in
  `GAME/prompts/characters/`. A character is a temperament and a private
  goal, not a list of moves: the Lawyer reads slowly and literally, the
  Steward wants the rules to get better, the Trickster wants surprise,
  the Player wants to win outright, and the Zen Master teaches
  by paradox and wants the game to meet a question its rules cannot settle. Code Nomic adds the Tinkerer, who
  reads the rules as a machine; Prose Nomic adds the Comedian, who hears
  every sentence twice, the Designer, who wants new kinds of play, and the
  Logician, who wants paradoxes that change the game and would like to win by one.

## Code Nomic

The rules are programs in a small dialect of Scheme, and the engine that
runs the game is made of the same rules, so players can rewrite it too.

### The starting rules

Every game starts from the same constitution of forty short rules
(`code-nomic/initial-rules.scm`):

- Seats take turns in a fixed order. On your turn you either **propose** a
  bill or **pass**.
- If you propose, the seats may send each other private messages. Then each
  seat makes one speech, and the proposer speaks last. Then everyone votes.
- A bill passes with a majority of all seats. A bill that touches a
  *protected* rule needs every seat. At the start only two rules are
  protected: the engine's main loop and the vote-counting rule.
  Protection guards a rule's text, not the rules it calls, so a majority
  can still change what a protected rule does by amending those.
- You score 1 point for your turn, plus 3 if your bill passed.
- The first seat to reach 20 points wins.
- A bill must actually change something: empty or cosmetic bills are
  rejected.

That is the whole game on turn 1. Everything else is invented by the
players.

### How the game can change

A bill is a list of edits to the program that is the game, each with an
English explanation. Its items can:

- **add, amend or repeal a rule**: any procedure, including the ones that
  score, find the winner, order the debate or run a turn;
- **define a variable**: new state, such as a treasury, a clock or a
  charter;
- **add or remove an action**: a new verb a player can use on their turn,
  beside propose and pass;
- **add a macro**: new syntax for the game's language;
- **protect or unprotect** rules.

The explanations may be persuasive, selective or misleading; the code is
what counts. Because the rules are code, a bill can do far more than set
a number:

- **Rules can read and rewrite rules.** Each rule's source is stored in the
  game state as data, so one rule can read another, edit it and write it
  back. In one game a rule rewrote its own source every turn to count its
  age.
- **There is one namespace.** A rule named after a built-in procedure
  replaces it everywhere. Redefining `last`, for example, changed which
  word of a speech counted, without touching the rule that used it.
- **The engine is made of rules.** The turn loop, the phases of a turn
  and the order of play can all be amended like anything else.
- **The whole language is available.** Players have used continuations
  (`call/cc`) to score a turn twice, exact fractions to make a finish line
  that approaches 50 forever, and macros to hide what a rule does from
  someone reading its source.

### Guards

Every step runs with limits on fuel (time) and memory, so no rule,
however hostile, can hang or exhaust the game. A step that crashes or
runs out is rolled back as a *constitutional crisis*, and the game goes
on under the old rules. After three crises in a row the host restores the
last rules that worked. Numbers are exact (no floating point) and game
data is immutable.

### How the agents play

An agent answers in Scheme, checked by the game's own reader (one retry
if it cannot be read). Before it answers it can use a few tools, all on
a copy of the game, so nothing it tries touches the real one:

- `read_rules`: the source and glossary of any rule;
- `read_state` and `read_past_state`: the game state now or after any
  earlier step;
- `run_scheme`: evaluate code in the game's world;
- `simulate_bill`: enact a bill as if it had passed and run the engine
  for a few steps, to see what it really does.

### How it works

- **The language.** A Scheme interpreter written in Scheme, with fuel and
  memory limits (`code-nomic/lib/`). Try it by hand with `make repl`
  (see **Install and run**).
- **The game.** The whole state, rules included, is one immutable value.
  The prelude (`code-nomic/prelude.scm`), a library of standard
  procedures, is part of the state and can be amended too.
- **The host** (`code-nomic/bin/host.scm`, on Chibi-Scheme) runs the
  engine step by step, saves every step, and talks JSON Lines on stdin
  and stdout to the Python client that seats the players.

## Prose Nomic

Ordinary Nomic, played by the same kind of agents: the rules are numbered
paragraphs of English, and a model reads and carries them out.

### The starting rules

The starting rules (`prose-nomic/initial-rules.md`) are written for this
project in the structure of Suber's Nomic, with the turn, scoring,
target and timing matched to Code Nomic's.

- **Immutable rules, 101 to 111.** What a rule change is (enact, amend,
  repeal, or *transmute*, which makes a rule mutable or immutable); only
  mutable rules may be amended or repealed; transmuting needs every vote;
  changes take effect from the next turn; new rules take the next number;
  an immutable rule beats a mutable one, and a lower number beats a
  higher; whatever the rules do not forbid is allowed, except changing
  the rules; a proposal must actually change the rules; and the Clerk
  keeps the record and the scores, is not a player, and follows every
  judgment.
- **Mutable rules, 201 to 209.** The turn order; propose or pass (a
  proposal gives the full text of the change and an explanation, which
  may be persuasive, selective or misleading); one private message each;
  one speech each, proposer last; a simultaneous vote, adopted with more
  than half of all players; 1 point a turn and 3 for an adopted proposal;
  20 points to win, ties to the earliest seat; judgment; and what
  happens to a player who does not answer.

Players can rewrite any of the mutable rules, and with every vote can
make an immutable rule mutable and then change it.

### The Clerk

The Clerk (`prose-nomic/prompts/clerk.md`; Claude Opus 5.5 unless
`--clerk-model` or `models.toml` names another) plays the part of Code
Nomic's engine. Each step it reads the rules in
effect, the state, the recent record and the latest replies, and returns
one structured step: what to record, new scores, adopted rule changes,
other values the rules create (offices, tokens, counters), and whom to
ask what next. The program checks the step is well formed (one retry),
carries it out, asks the seats, and saves.

- **It applies the rules as written**, literally: the words count, not
  what their author meant. When a rule is ambiguous it chooses the plain
  reading and says in the record how it read it.
- **It rules on meaning only when it matters.** When it checks a
  proposal it says only whether it is valid and when it would take
  effect; what the words mean is decided when the rule is applied, or
  when someone calls for judgment.
- **It never sees private messages**, only who wrote to whom.
- **Its authority comes from the rules.** The standard rules make it the
  first court (rule 110), so it reads unclear rules itself. Suber's rules
  (`--rules suber`) do not mention a Clerk, so there it is only a scribe:
  when an unclear rule matters, it asks the current player for a reading
  and the others to accept or dispute it, and disputes go to the Judge.

### Judgment

Any answer can carry a dispute: a claim that a move, or the Clerk's own
reading of a rule, breaks the rules. The Judge is the player after the
current one (or the next who is not a party); the judgment stands unless
more than half of the other players overrule it. This is Prose Nomic's
answer to Code Nomic's crises: an argument about the words, settled by
the players.

### How the agents play

An agent answers in plain English: a proposal with its full text, a
private message (`to NAME: …`), a speech, a vote with a reason, or a
judgment. There is nothing to run or simulate, so reading the rules
closely is the whole game. Its one tool, `read_record`, reads an earlier
turn of the public record that its prompt no longer shows in full.

### Guards

A turn that runs 40 steps is ended by the program, and three failed Clerk
steps in a row stop the game, which can then be resumed.

## Install and run

Requires [Chibi-Scheme](https://github.com/ashinn/chibi-scheme) (for
Code Nomic), [uv](https://docs.astral.sh/uv/) and access to a model
provider: an Anthropic API key, or Microsoft Foundry (see **Models** below).

```
brew install chibi-scheme uv
make setup
echo 'ANTHROPIC_API_KEY=...' > .env
make test
```

For Microsoft Foundry, install its client and sign in instead (or as well):

```
uv sync --extra foundry       # a plain uv sync or make setup removes it again
az login
cp models.example.toml models.toml   # then set the Foundry project's endpoint
```

Play Code Nomic with four AI players, each on its own model:

```
./metanomicon code new games/demo \
  --seat ada=agent:lawyer@claude-opus-5-5 \
  --seat bob=agent:steward@claude-haiku-5-5 \
  --seat cy=agent:trickster@claude-fable-5-2 \
  --seat dee=agent:player \
  --tool-calls 4 --max-turns 60
```

Play Prose Nomic, here a shorter game to 12 points:

```
./metanomicon prose new games/p1 \
  --seat ada=agent:comedian --seat bob=agent:trickster \
  --seat cy=agent:player --seat dee=agent:lawyer \
  --tool-calls 4 --max-turns 20 --target 12
```

Try Code Nomic's own Scheme, the language the rules are written in, at
its REPL. Every input runs under the game's fuel and memory limits, and
each answer shows the fuel it used:

```
make repl
mn> (define (square x) (* x x))
;; fuel 1
mn> (square 1/3)
1/9
;; fuel 7
mn> (let loop () (loop))
;; out-of-fuel
mn> ,quit
```

`,fuel N` and `,memory N` change the limits for later inputs. Without make,
run `chibi-scheme -I lib bin/repl.scm` in `code-nomic/`. This is the game
language, not Chibi's own Scheme: no mutation (`set-car!` and friends),
exact numbers only, and the prelude's procedures.

Resume a stopped game with `./metanomicon code resume DIR` or
`./metanomicon prose resume DIR`; the seats and options are saved with the
game, in `seats.json`.

**Seats.** `NAME=KIND`, in seat order. KIND is `human` (at this
terminal), `passer` (always passes, votes no), `supporter` (always passes,
votes yes) or `agent:CHARACTER`, optionally `@MODEL`.

**Models.** A model is named `PROVIDER/MODEL`, such as
`anthropic/claude-opus-5-5` or `foundry/gpt-5.2`; a bare `claude-...` name
means Anthropic's API. Two providers are built in:

- `anthropic`: needs `ANTHROPIC_API_KEY` in the environment or `.env`.
- `foundry` (Microsoft Foundry): run `uv sync --extra foundry` first.
  Claude models go through Foundry's Anthropic API, so prompt caching
  works; any other model in the project (GPT, DeepSeek, Llama, Mistral,
  Grok, ...) goes through the project's OpenAI-compatible API, named by its
  deployment name. Sign in with `az login`.

Copy `models.example.toml` to `models.toml` (gitignored) to set each
provider's endpoint, short names such as `gpt = "foundry/gpt-5.2"`, and the
default models for seats and the Clerk. Keys stay in `.env`. A game checks
that every model it uses is set up before it starts, and saves each seat's
model as `PROVIDER/MODEL` in `seats.json`. To support another service, add a
`ProviderKind` to `src/metanomicon/common/models.py`.

**Options for both games.** `--model` (agents without their own model;
default: `models.toml`'s, else Claude Sonnet 5.5), `--tool-calls` (per request, default 12),
`--time-limit` (seconds per request, default 300), `--max-tokens`
(longest answer, default 8000), `--max-turns`.
`--rules` (on `new`: the starting rules; `standard` is the game's own
`initial-rules` file, another name is a file in the game's `rulesets/`
folder, anything else a path. Prose Nomic has `--rules suber`, Suber's
original 1982 rules; the Clerk is given dice throws whenever the rules
mention dice).

**Code Nomic only.** `--seed`, `--no-messages` (start with private
messages off), `--show-records`.

**Prose Nomic only.** `--target N` (points to win, written into rule
207), `--clerk-model` (default: `models.toml`'s, else Claude Opus 5.5;
saved with the game, so resume keeps it).

## What a game leaves behind

Every game lives in its own folder:

- the public record (`record.scm` in Code Nomic, `record.md` in Prose
  Nomic) and every step, numbered, in `steps/`;
- `private/`: the private messages each seat received;
- `agents/`: each agent's notebook and received messages, and a log of
  every prompt, tool call and reply, with the seat's model and character;
- in Prose Nomic, `clerk/log.jsonl`: every step the Clerk returned, with
  the rules it applied;
- `seats.json`: who sat where, as what, on which model.

## Repository

The game engine of Code Nomic is Scheme. Everything else is Python: the
terminal client, Prose Nomic and its Clerk, and the AI players, which are
built on [Microsoft Agent Framework](https://github.com/microsoft/agent-framework)
(MAF; the `agent-framework-core` package, plus one package per model
provider). Each request to a seat or the Clerk is a MAF `Agent` run with a
structured answer and, for players, MAF tools that query the game.

```
code-nomic/          Code Nomic: the interpreter (lib/), prelude, starting rules,
                     host, Scheme tests, and prompts (guide, characters)
prose-nomic/         Prose Nomic: starting rules (and rulesets/) and prompts
                     (guide, Clerk, characters)
src/metanomicon/     the Python for both: common/ (models, llm, prompts, memory),
                     code_nomic/, prose_nomic/, cli.py
tests/               Python tests
docs/                the design document
annotated-games/     records of past games, with commentary
models.example.toml  the format of models.toml (providers, aliases, defaults)
games/               saved games (not in git)
```

The design, and the decisions behind it, are in
`docs/Metanomicon Design Document.md`.

## License

[MIT](LICENSE): use, change and share it freely, keeping the copyright
notice. The exception is Peter Suber's
Initial Set of Rules in `prose-nomic/rulesets/` (`suber.md`, and
`suber-30.md`, which changes one rule), which is Suber's text and is not
covered by this license.
