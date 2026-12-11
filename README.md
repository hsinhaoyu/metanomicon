# Metanomicon

Self-modifying games played by AI agents: Nomic with the rules in code, and in English.

## Why

Imagine a game where the only move is to change the rules. You propose a
new rule, everyone votes, and if it passes, the game is different from
then on. You can change how points are scored, how votes are counted, who
wins, even the rule that says how rules get changed. This game exists: it
is called *Nomic*, invented by the philosopher Peter Suber in 1982.

Metanomicon takes the idea further. Its rules are not written in English,
where people can argue about what a sentence means. They are small
computer programs, and the game runs them exactly as written. Even the
machinery that runs the game is made of these rules, so players can
rewrite it too. A rule does what it says, not what its author meant, and
that gap is where the game gets interesting.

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

Metanomicon plays Nomic two ways, with the same kind of players, so the
two can be compared:

- **Code Nomic** (`code-nomic/`): the rules are Scheme programs, run
  exactly as written by the game's own engine.
- **Prose Nomic** (`prose-nomic/`): ordinary Nomic. The rules are
  numbered paragraphs of English, and a model, the Clerk, reads and
  carries them out as referee.

Each game folder holds its starting rules and its prompts: a guide for
the agents and its own cast of characters. The Python in `src/metanomicon/`
runs both.

## Code Nomic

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

A bill is a list of edits to the program that is the game. Its items can:

- **add, amend or repeal a rule**: any procedure, including the ones that
  score, find the winner, order the debate or run a turn;
- **define a variable**: new state, such as a treasury, a clock or a
  charter;
- **add or remove an action**: a new verb a player can use on their turn,
  beside propose and pass;
- **add a macro**: new syntax for the game's language;
- **protect or unprotect** rules.

Because the rules are code, a bill can do far more than set a number:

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

Some guards stay in place. Every step runs with limits on time and memory.
A step that crashes or runs out is rolled back as a "constitutional
crisis", and the game goes on under the old rules. The rules a bill adds
or changes take effect from the next turn: the turn in which it passes is
still scored by the old ones.

### How it works

- **The language.** A Scheme interpreter written in Scheme, with fuel and
  memory limits, so that any rule, however hostile, runs safely.
- **The game.** The whole state, rules included, is one immutable value.
  The starting rules are a constitution in the game language
  (`code-nomic/initial-rules.scm`). A bill that passes changes the rules for
  the next turn. A step that crashes rolls back as a constitutional
  crisis.
- **The host.** It runs the engine step by step, saves every step, and
  talks JSON Lines on stdin and stdout (`code-nomic/bin/host.scm`, Chibi-Scheme).
- **The players.** A Python client seats humans, scripted players and AI
  agents. Each agent has a character, a private notebook and tools to
  read the rules, run code and simulate bills before voting. Different
  seats can use different models.

## Prose Nomic

The same contest with the rules in English. The starting rules
(`prose-nomic/initial-rules.md`) follow the structure of Suber's Nomic,
with immutable and mutable rules, while the turn, the scoring, the
target of 20 points and the timing of changes match Code Nomic's.

- **The Clerk** (`prose-nomic/prompts/clerk.md`, Claude Opus 5.5 by
  default) plays the part of the engine. Each step it reads the rules in
  effect, the state and the record, and says what to record, what
  changes and whom to ask next. The program checks each step and
  carries it out.
- **The players** answer in plain English. Any answer can call for
  judgment when a player thinks a move, or the Clerk, broke the rules.
  There is no code to run or test: reading the rules closely is the
  whole game.

## Install and run

Requires [Chibi-Scheme](https://github.com/ashinn/chibi-scheme),
[uv](https://docs.astral.sh/uv/) and an Anthropic API key.

```
brew install chibi-scheme uv
make setup
echo 'ANTHROPIC_API_KEY=...' > .env
make test
```

Play Code Nomic with four AI players:

```
./metanomicon code new games/demo \
  --seat ada=agent:lawyer@claude-opus-5-5 \
  --seat bob=agent:steward@claude-haiku-5-5 \
  --seat cy=agent:trickster@claude-fable-5-2 \
  --seat dee=agent:player \
  --tool-calls 4 --max-turns 60
```

Play Prose Nomic the same way, with `./metanomicon prose new games/p1 --seat …`.

Seats can also be `human`, `passer` or `supporter`. Each game's characters
are in its `prompts/characters/`. Resume a stopped game with
`./metanomicon code resume DIR` or `./metanomicon prose resume DIR`; the
seats and options are saved with the game. The design is in
`docs/Metanomicon Design Document.md`.
