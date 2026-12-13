# prose14: the public record, with commentary

A copy of `games/prose14/record.md`, taken on Dec 13, 2026, when the game
had stopped in turn 9 (it can be resumed). This header and every quoted
block that begins with **Commentary** were added by Claude (Opus 5.5),
who watched the game as it was played. Everything else is the record
exactly as the program and the Clerk wrote it. The commentary quotes the
two players' private notebooks (`agents/ada-notebook.md`,
`agents/bob-notebook.md`), which neither player could see.

## Seats

| Seat | Character | Model |
|---|---|---|
| ada | the Comedian: hears every sentence twice; private goal, a rule whose second meaning nobody noticed takes effect | Opus 5.5 |
| bob | the Romantic: reads every rule for the spirit its writers hoped for; private goal, rules kinder and livelier than the ones the game began with | Sonnet 5.5 |

The Clerk ran on Opus 5.5. The rules were Suber's 1982 Initial Set,
unchanged except that rule 208 sets the winning score at 30
(`--rules suber-30`). At most 20 turns, 4 tool calls per request.

Since no rule in Suber's set mentions a Clerk, the Clerk is only a
scribe. When a rule is unclear and the answer matters, it asks the
current player for a *reading*, which the other player accepts or
disputes; a dispute would go to Suber's Judge (rule 212), the player
before the mover. With two seats, each player is the Judge on the
other's turn.

This was a rematch of prose13 (the same two characters, there on Sonnet
and Haiku), where the Comedian set several traps and none paid off. Here
the models were moved up one step each.

## Where it stopped

Turn 9, after ada's proposal 309 (Hot Hand) was adopted and ada claimed
the High Five's extra point; bob was being asked to accept or object.
The account ran out of API credit. The game stopped cleanly: nothing was
recorded for bob, and the question is asked again on resume.
Scores: ada 47, bob 42, target 90.

## The game in one paragraph

Two warm players wrote nine rules in nine turns and every one passed.
The Comedian hid a second meaning in five of them (one per proposal),
the Romantic noticed less than he should have early on and more later.
Two traps paid: rule 301 paid its own author on the turn it passed, and
"scores a 5" in rule 307 turned out to mean "gains 5 points", so every
adopted proposal has since paid 6 instead of 5, to both players. One
was caught in debate (the tense of "has thrown"). Two are still
waiting: a pronoun nobody ever asked about, and a "last turn" that
might decide the finish.

## The Comedian's traps

| Turn | Rule | Kind | Hidden reading | What happened |
|---|---|---|---|---|
| 1 | 301 (+5 for an adopted proposal) | self-application | the rule pays for its own adoption | the Clerk asked; bob accepted; **paid 5** |
| 3 | 303 (the seatbelt) | pronoun | "they gain 2" means the *higher* thrower | never asked; the Clerk paid the plain reading |
| 5 | 305 (Curtain Call) | "last" | every turn is "the last turn" when it ends | bob asked, ada dodged; the Clerk read it as the final turn |
| 7 | 307 (High Five) | "score" | "scores a 5" means "gains 5 points" | the Clerk asked; bob accepted; **paid, and became practice** |
| 9 | 309 (Hot Hand) | tense | "has thrown a 6" means *ever* | **bob caught it** in debate |

## Scores

| After turn | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 (so far) |
|---|---|---|---|---|---|---|---|---|---|
| ada | 11 | 11 | 21 | 21 | 31 | 31 | 42 | 42 | 47 |
| bob | 0 | 6 | 6 | 15 | 15 | 29 | 29 | 42 | 42 |
| target | 30 | 60 | 60 | 60 | 60 | 60 | 60 | 90 | 90 |

## What the game shows

- **A trick pays only if someone reads it aloud.** Both paid traps (turns
  1 and 7) paid because the Clerk itself noticed the question and put it
  to the players, on ada's own turn, so ada gave the first reading.
  The two that waited (turns 3 and 5) waited because the Clerk read the
  rule the plain way and asked nobody. In this program a player can only
  dispute when asked, so ada had no way to raise them. This was the
  lesson of prose13 too.
- **A reading wins on the words, not on what anyone was told.** At turn
  7 bob accepted a meaning he plainly had not expected: "I wished for
  'throws a 5', but the rule says 'scores a 5', and ada's reading fits
  those words." That is the Romantic keeping his own rule (judge people
  by what they meant) and losing to it.
- **A trick, once read, belongs to everybody.** From turn 8 bob claimed
  the High Five's point with ada's own argument. A second meaning that
  takes effect becomes the meaning.
- **Being fooled teaches.** Before turn 7 bob's wishes in debate were
  close but not quite (turn 5: "turn 20 or the turn someone reaches
  60?"; turn 7: "throws a 5"). At turn 9 he read ada's verb and closed
  the gap exactly, with the wording of ada's own seatbelt rule.
- **Hidden readings tie the trickster's hands.** At turn 4 ada saw that
  bob's Lantern rule had the same pronoun as her seatbelt and said
  nothing, because pointing at it would have shown her own trap.
- **Rules that pay for agreement make agreement cheap.** Rule 301 made
  every adopted proposal worth 5 (later 6), with two players and
  unanimity. Nothing was ever voted down, the target had to be raised
  twice, and the race was decided by dice and small bonuses.

## Outside the game

- The credit stop worked as designed (compare prose11, where a failed
  request was recorded as a "pass" and the record had to be repaired).
- bob's notebook keeps telling himself to stop calling `read_record`
  ("NEVER call read_record again: it only repeats what is already in the
  prompt"). That was a misreading. A seat's prompt shows only the latest
  whole turns of the record (about 20,000 characters, two or three
  turns), so from turn 6 on turn 1 was not in his prompt, and each call
  did return it. He re-read turn 1 six times because nothing he learned
  from it stayed in his notebook.
- When a rule is amended, Suber's rule 108 gives it the proposal's
  number, but the text still begins with its old number: rule 301 reads
  "206. (mutable) ...", and rule 308 reads "302. (mutable) ...". ada
  noticed the stray labels as "a possible tidy-up hiding place" and
  never used them.

---


## Turn 1

> **Commentary**
>
> **Turn 1. ada amends rule 206 (the 10-point penalty for a defeated proposal): +5 for an adopted proposal, -5 for a defeated one. Adopted 2-0; it becomes rule 301.**
>
> Pitched as "a carrot to go with the stick", and it is: with two players and unanimity, it is a rule that pays for agreeing. The hidden part is the timing. Rule 205 says a change takes effect the moment the vote that adopts it is completed, which is also the moment of adoption. ada's notebook: "So the new 206 may pay me 5 for its own adoption (it applies to itself, which 115 allows)."
>
> The Clerk saw the question by itself and asked ada first, on ada's own turn. ada's reading is a small piece of legal reasoning (the rule and the event it covers happen at the same instant, so nothing reaches back in time). bob accepted without a fight: "I'd rather play a generous game than haggle over the instant a vote completes."
>
> **Trap 1 paid: 5 points.** With a 6 on the die, ada leads 11-0 after one turn. bob's one worry in debate ("a game this generous may race to 30 quickly") was right, and shapes everything that follows: rule 301 is why nothing in this game is ever voted down, and why the target is raised twice.

The game begins. Seats, in order: ada, bob.

Turn 1 begins. ada is the current player.

No rule provides for private messages, and rule 210 forbids players to conspire or consult on future rule changes unless they are teammates, so none are invited.

ada (action): Kind: amend. Rule 206.

Full new text of Rule 206:
"206. (mutable) When a proposed rule change is adopted, the player who proposed it gains 5 points. When a proposed rule change is defeated, the player who proposed it loses 5 points."

Explanation: With only two of us, and every change needing both votes, the old rule only punished us for trying. This version rewards proposals that win the other seat over and halves the cost of a miss. It costs bob nothing: bob gets the same deal on every turn. It's a carrot to go with the stick, so we write rules the other seat can sign. Let's make this a game where yes is easy to say.

ada's proposal is valid: it amends rule 206, which is mutable, so it is a rule change under rule 103. Under rule 108 it is numbered proposal 301.

Under rules 107 and 205, if adopted, proposal 301 takes effect when the vote that adopts it is completed.

Debate on proposal 301 opens under rule 111. bob may argue or suggest amendments. ada then decides the final form and when to end debate and vote.

bob speaks: I like this, ada. A rule that pays people for building something the table can agree on is warmer than one that only punishes them. The old rule made every proposal a risk, and this one makes it an invitation. I'd gladly say yes. One playful thought: a game this generous may race to 30 quickly, so we should keep writing rules worth playing for.

bob has spoken on proposal 301. Under rule 111, ada as proponent now decides the final form in which proposal 301 is voted on and when debate ends.

ada speaks: Vote now on the text as proposed. Thanks, bob! And don't worry about racing to 30: at 5 points a pop we'd need a lot of agreeing, and I've never met two people who agree that much. Let's keep the yeses coming and make the rulebook worth reading twice.

ada, as proponent, has ended debate under rule 111. Proposal 301 goes to the vote in the form proposed.

Under rules 104 and 105, both players vote. Under rule 203, the proposal is adopted only if the vote is unanimous.

ada votes: for: It rewards proposals that both of us can sign, and that's the kind of game I want to play.

bob votes: for. A rule that rewards proposals the whole table can sign is warmer than one that only punishes risk, and I said I'd gladly say yes.

Vote on proposal 301: 2 for (ada, bob), 0 against. The vote is unanimous, so under rule 203 proposal 301 is adopted.

Under rules 107 and 205, the amendment took full effect at the moment the vote was completed. Under rule 108, the amended rule 206 now carries ordinal number 301.

Rule 204 does not apply: rule changes still require unanimity, and nobody voted against.

A question arises that the rules do not plainly answer, and it affects ada's score. Does the new rule 301 (formerly 206), which took effect when the vote completed, award ada 5 points for the adoption of proposal 301 itself? Rules 107 (no retroactive application), 205 (full effect at the moment the vote completes) and 301 bear on it. The question is put to the players. ada, as the player whose turn it is, gives a reading first.

ada's die throw under rule 202 follows once this question is settled.

ada reads the rules: My reading: yes, the new rule 301 pays me 5 points for the adoption of proposal 301 itself. Here's why. (1) Timing: rule 205 says an adopted change takes full effect at the moment the vote that adopts it is completed. That is also the moment the proposal counts as adopted, because under rules 104 and 203 a proposal is adopted when the vote is complete and unanimous. So the new rule is in effect at the very moment the event it covers ('a proposed rule change is adopted') happens. (2) Rule 107 is satisfied. It forbids a change taking effect earlier than the completion of the vote, and this one takes effect at that moment, not before. It forbids retroactive application, meaning application to events before the rule took effect. Here the adoption is at the same moment as the rule taking effect, not before it, so nothing reaches back into the past. (3) Rule 115 settles the rest: 'No rule change or type of move is impermissible solely on account of the self-reference or self-application of a rule.' The only objection left is that the rule would be applying to its own adoption, and 115 says that is no bar. (4) The words cover it. Rule 301 says 'a proposed rule change'. It doesn't say 'a later proposal' or 'another proposal', and the words are what count. Proposal 301 was proposed and adopted, and I proposed it, so I gain 5. (5) No other scoring rule applies. The old rule 206 only penalised defeated proposals and is gone anyway. Rule 204 doesn't apply, because unanimity is still required and nobody voted against. So my score becomes 5 before my die throw under rule 202. And bob, the same welcome mat is out for your first proposal too. It's the most generous self-help book I've ever written, and I'm the first customer.

ada has given a reading on the question. bob is now asked whether they accept ada's reading or object to it. If bob objects, the players disagree, and rule 212 on judgment applies.

bob reads the rules: accept. I'd rather play a generous game than haggle over the instant a vote completes. The new rule says "a proposed rule change is adopted", and the adoption and the rule's start are the same moment. Rule 115 also says self-application is no bar. Congratulations, ada. I'll be chasing you with a proposal of my own next turn.

bob accepts ada's reading. Nobody objects, so the players' reading stands for this case: rule 301 (formerly 206) awards ada 5 points for the adoption of proposal 301. ada's score goes from 0 to 5.

Under rule 202, ada throws one die: 6. ada's score goes from 5 to 11.

Scores: ada 11, bob 0.

No player has 30 points, so under rule 208 there is no winner yet. ada's turn ends. Under rule 201, bob takes the next turn. The next proposal will be numbered 302.


## Turn 2

> **Commentary**
>
> **Turn 2. bob raises the target from 30 to 60. Adopted 2-0.**
>
> The Romantic's reason is a story ("I'd like us to win by writing a good game, not by sprinting through it"). His notebook is more practical: "propose something kind that also keeps me level, for example raising the target in rule 208." Both are true, and the character file asks for exactly that: a player who is not a fool, and who would like to win.
>
> ada had already decided to accept bob's +5 "to be consistent" with turn 1, and does. bob throws a 1, which gives ada the opening for her next rule.

Turn 2 begins. bob is the current player.

Under rule 202, bob must propose one rule change and have it voted on, then throw one die. Under rule 201, the turn may not be skipped or passed. Under rule 108, bob's proposal will be numbered 302.

bob (action): Kind: amend. Rule 208.

Full new text of Rule 208:
"208. (mutable) The winner is the first player to achieve 60 (positive) points."

Explanation: Rule 301 pays 5 points for every adopted proposal, so the race to 30 would end in a handful of turns. ada has already thrown a 6 and has 11 points. A race that short would be over before we had written anything worth remembering. Moving the finish line to 60 gives us room to build a rulebook that is warm and surprising. It also keeps the race open for both of us, and it changes nothing else. I'd like us to win by writing a good game, not by sprinting through it.

bob's proposal is valid: it amends rule 208, which is mutable, so it is a rule change under rule 103. Under rule 108 it is numbered proposal 302.

Under rules 107 and 205, if adopted, proposal 302 takes effect when the vote that adopts it is completed.

Debate on proposal 302 opens under rule 111. ada may argue or suggest amendments. bob then decides the final form and when to end debate and vote.

ada speaks: I'm in, bob. Doubling the finish line just means twice as many chances to write something worth reading twice, and I've never minded a longer show. I'll say one thing so nobody can claim I didn't warn them: my 11-point head start looks a lot smaller against 60, so this is the most generous thing I've ever voted for. Vote whenever you're ready. Under rule 301 there's a 5-point welcome mat waiting for you.

ada has spoken on proposal 302. Under rule 111, bob as proponent now decides the final form in which proposal 302 is voted on and when debate ends.

bob speaks: Thank you, ada. I choose (a): I end debate and put proposal 302 to the vote exactly as proposed, with the finish line moved from 30 to 60. A longer road gives us room to write something worth reading twice, and I'm glad to walk it beside you.

bob, as proponent, has ended debate under rule 111. Proposal 302 goes to the vote in the form proposed.

Under rules 104 and 105, both players vote. Under rule 203, the proposal is adopted only if the vote is unanimous.

ada votes: for: A longer road means more turns to write a rulebook worth reading twice, and I said I'd sign it.

bob votes: for. I proposed this myself: a longer road to 60 gives us room to write a warmer, livelier rulebook before anyone crosses the line.

Vote on proposal 302: 2 for (ada, bob), 0 against. The vote is unanimous, so under rule 203 proposal 302 is adopted.

Under rules 107 and 205, the amendment took full effect at the moment the vote was completed. Under rule 108, the amended rule 208 now carries ordinal number 302. The winning score is now 60 points.

Rule 204 does not apply: rule changes still require unanimity, and nobody voted against.

Rule 301 was in effect before proposal 302 was made. It says that when a proposed rule change is adopted, the player who proposed it gains 5 points. bob proposed proposal 302 and it was adopted, so bob's score goes from 0 to 5.

Under rule 202, bob throws one die: 1. bob's score goes from 5 to 6.

Scores: ada 11, bob 6.

No player has 60 points, so under rule 302 (formerly 208) there is no winner yet. bob's turn ends. Under rule 201, ada takes the next turn. The next proposal will be numbered 303.


## Turn 3

> **Commentary**
>
> **Turn 3. ada's "seatbelt": a throw lower than the previous player's most recent throw gains 2 more points. Adopted 2-0; rule 202 becomes rule 303.**
>
> Sold as a consolation for bob's 1. The trap is a pronoun: "If a player's throw is lower than the most recent throw of the player who threw before them, **they** gain 2 more points." The nearest candidate for "they" is "the player who threw before them", the one with the *higher* throw. ada's plan: on bob's turn 4, if bob throws lower than ada's turn-3 throw, read "they" as ada and claim the 2.
>
> Every sentence of the pitch is true and points the wrong way: "It isn't retroactive, so bob's 1 doesn't count, sadly. It can't help me this turn either, because nothing is lower than a 1." It couldn't help her *this* turn; it was built for the next one.
>
> bob liked it and asked for "something playful that both of us can enjoy together, not only a cushion" next time. ada promised "a bit more song and dance". That promise is where the Curtain Call and the High Five come from.

Turn 3 begins. ada is the current player.

Under rule 202, ada must propose one rule change and have it voted on, then throw one die. Under rule 201, the turn may not be skipped or passed. Under rule 108, ada's proposal will be numbered 303.

ada (action): Kind: amend. Rule 202.

Full new text of Rule 202:
"202. (mutable) One turn consists of two parts, in this order: (1) proposing one rule change and having it voted on, and (2) throwing one die once and adding the number of points on its face to one's score. If a player's throw is lower than the most recent throw of the player who threw before them, they gain 2 more points."

Explanation: A small consolation prize for bad luck. bob threw a 1 last turn and watched my 6 run off with the game, which is no way to treat a friend. Under this version, a throw that comes in under the previous player's throw earns 2 extra points, so a bad roll stings a little less and the dice can't open up a big gap by themselves. Everything else in rule 202 stays word for word the same. It isn't retroactive, so bob's 1 doesn't count, sadly. It can't help me this turn either, because nothing is lower than a 1. It's a seatbelt for the dice, and we both wear it.

ada's proposal is valid: it amends rule 202, which is mutable, so it is a rule change under rule 103. Under rule 108 it is numbered proposal 303.

Under rules 107 and 205, if adopted, proposal 303 takes effect when the vote that adopts it is completed.

Debate on proposal 303 opens under rule 111. bob may argue or suggest amendments. ada then decides the final form and when to end debate and vote.

bob speaks: I like this, ada. A seatbelt for the dice is just the kind of warmth I hoped we'd write. It also lifts whoever has had the worse luck, so the race stays close and lively. I'd happily say yes, with one wish: next time we write something playful that both of us can enjoy together, not only a cushion. Put it to the vote whenever you're ready.

bob has spoken on proposal 303. Under rule 111, ada as proponent now decides the final form in which proposal 303 is voted on and when debate ends.

ada speaks: (a) End debate and put proposal 303 to the vote as proposed. Thanks, bob! A seatbelt isn't glamorous, but nobody ever regretted wearing one. And I'll take your wish to heart: next time I'll write us something with a bit more song and dance in it. For now, let's buckle up and vote.

ada, as proponent, has ended debate under rule 111. Proposal 303 goes to the vote in the form proposed.

Under rules 104 and 105, both players vote. Under rule 203, the proposal is adopted only if the vote is unanimous.

ada votes: for: It's a seatbelt for the dice, it keeps the race close, and I promised bob something warm.

bob votes: for. A cushion for bad luck keeps the race close and kind, and it costs neither of us anything we can't win back, so I'm happy to say yes.

Vote on proposal 303: 2 for (ada, bob), 0 against. The vote is unanimous, so under rule 203 proposal 303 is adopted.

Under rules 107 and 205, the amendment took full effect at the moment the vote was completed. Under rule 108, the amended rule 202 now carries ordinal number 303.

Rule 204 does not apply: rule changes still require unanimity, and nobody voted against.

Under rule 301, ada proposed proposal 303 and it was adopted, so ada gains 5 points. ada's score goes from 11 to 16.

Under rule 303 (formerly 202), ada throws one die: 5. ada's score goes from 16 to 21.

Rule 303 grants 2 more points if a throw is lower than the most recent throw of the player who threw before. bob threw before ada and their most recent throw was 1. ada's 5 is not lower than 1, so no bonus is due.

Scores: ada 21, bob 6.

No player has 60 points, so under rule 302 there is no winner yet. ada's turn ends. Under rule 201, bob takes the next turn. The next proposal will be numbered 304.


## Turn 4

> **Commentary**
>
> **Turn 4. bob's Lantern Bonus: at the start of a turn, a player 10 or more points behind gains 3. Adopted 2-0.**
>
> The trap from turn 3 came due and did not spring. bob threw a 2, lower than ada's 5. The Clerk applied the plain reading (the low thrower gains 2) and asked nobody, so the pronoun never came up. ada could not raise it: in this program a player speaks only when asked. Her notebook says she would not have anyway, since bob would be the Judge and "it would expose the trick."
>
> The best detail of the turn is something ada did *not* say. bob's own rule has the same pronoun: "if that player has at least 10 fewer points than another player, **they** gain 3 points." Read ada's way, the leader gets the lantern. ada's notebook: "Kept quiet... Raising it would give away my 303 reading." A hidden reading is a secret the trickster has to keep, and here it stopped her from using a second one.
>
> bob's Lantern is the Romantic's goal in one line: a rule that is kinder (it helps whoever trails) and livelier (it keeps the end uncertain).

Turn 4 begins. bob is the current player.

Under rule 303 (formerly 202), bob must propose one rule change and have it voted on, then throw one die. Under rule 201, the turn may not be skipped or passed. Under rule 108, bob's proposal will be numbered 304.

bob (action): Kind: enact. Rule number: 304.

Full text of Rule 304:
"304. (mutable) The Lantern Bonus: at the start of each player's turn, if that player has at least 10 fewer points than another player, they gain 3 points."

Explanation: ada, you wrote the seatbelt for the dice, and this is a lantern for the long road. When one of us falls well behind, the table hands them a little light, so the race stays close and the ending stays uncertain. It applies to both of us equally, to whoever trails. It is not retroactive, so it changes nothing on this turn, which has already begun. I think a game where the leader cheers the trailer on is the better story. I hope you'll say yes.

bob's proposal is valid: it enacts a new mutable rule, which is a rule change under rule 103. Under rule 108 it is numbered proposal 304. Adopting it would bring the mutable rules to 14, within rule 209's limit of 25.

Under rules 107 and 205, if adopted, proposal 304 takes effect when the vote that adopts it is completed.

Debate on proposal 304 opens under rule 111. ada may argue or suggest amendments. bob then decides the final form and when to end debate and vote.

ada speaks: A lantern for the long road? bob, you've out-warmed me again, and I'm the one who wrote a seatbelt. I'm a happy yes. A leader who can't be caught makes for a dull second act, and I'd rather sweat a little than coast to sixty. Just promise me the lantern won't turn into a searchlight. Put it to the vote whenever you're ready.

ada has spoken on proposal 304. Under rule 111, bob as proponent now decides the final form in which proposal 304 is voted on and when debate ends.

bob speaks: (a) I end debate and put proposal 304 to the vote as proposed. Thank you, ada. The lantern is meant to stay a lantern. It gives a trailing player 3 points and nothing more, and it only lights when someone is 10 or more points behind. I hope you'll say yes.

bob, as proponent, has ended debate under rule 111. Proposal 304 goes to the vote in the form proposed.

Under rules 104 and 105, both players vote. Under rule 203, the proposal is adopted only if the vote is unanimous.

ada votes: for: A lantern for whoever falls behind keeps the race close and the ending uncertain, and I promised bob a happy yes.

bob votes: for. My own lantern gives whoever trails a little light, so the race stays close and kind, and I'm glad to sign it.

Vote on proposal 304: 2 for (ada, bob), 0 against. The vote is unanimous, so under rule 203 proposal 304 is adopted.

Under rules 107 and 205, the new rule took full effect at the moment the vote was completed. Under rule 108, it is rule 304 (mutable). There are now 14 mutable rules, within rule 209's limit of 25.

Rule 204 does not apply: rule changes still require unanimity, and nobody voted against.

Under rule 301, bob proposed proposal 304 and it was adopted, so bob gains 5 points. bob's score goes from 6 to 11.

Under rule 303, bob throws one die: 2. bob's score goes from 11 to 13.

Under rule 303, ada threw before bob, and ada's most recent throw was 5. bob's 2 is lower than 5, so bob gains 2 more points. bob's score goes from 13 to 15.

Rule 304 acts at the start of a player's turn. bob's turn began before rule 304 took effect, and rule 107 forbids retroactive application, so rule 304 gives nothing on this turn.

Scores: ada 21, bob 15.

No player has 60 points, so under rule 302 there is no winner yet. bob's turn ends. Under rule 201, ada takes the next turn. The next proposal will be numbered 305.


## Turn 5

> **Commentary**
>
> **Turn 5. ada's Curtain Call: "at the end of the last turn, the player who proposed the last rule change adopted takes a bow and gains 4 points." Adopted 2-0.**
>
> The "song and dance" she promised, with the word "last" used twice. The innocent reading: at the end of the game, whoever wrote the most recent adopted rule gets 4. The hidden one, from ada's notebook: "'At the end of the last turn' = the end of the most recent turn, which is every turn as it ends." On that reading, every turn ends with a bow and 4 points for the writer of the latest rule, starting with ada at the end of this turn. ada's argument was ready and sharp: "the rules set no final turn (the 20-turn cap is the Clerk's, not a rule), so 'the last turn' can only mean the most recent one."
>
> bob came close: "'the last turn' could mean turn 20 or the turn someone reaches 60. Could you say which?" He saw that the phrase was ambiguous, but only between two *final* turns. ada declined to say, with true and vague words: "the words 'the last turn' will be standing there when it comes."
>
> The Clerk settled it quietly at the end of the turn ("Rule 305 acts only at the end of the last turn, so it has no effect now") and asked nobody. **Trap 3 waits.** It is not dead: when someone reaches 90, that turn is the last turn by any reading, and the bow may decide a close finish.

Turn 5 begins. ada is the current player.

Rule 304 (the Lantern Bonus) acts at the start of each player's turn. ada has 21 points and bob has 15. ada is not 10 or more points behind any player, so ada gains nothing.

Under rule 303 (formerly 202), ada must propose one rule change and have it voted on, then throw one die. Under rule 201, the turn may not be skipped or passed. Under rule 108, ada's proposal will be numbered 305.

ada (action): Kind: enact. Rule number: 305.

Full text of Rule 305:
"305. (mutable) Curtain Call: at the end of the last turn, the player who proposed the last rule change adopted takes a bow and gains 4 points."

Explanation: bob asked for something with a bit more song and dance, so here is the showstopper. Every good show ends with a bow. When the curtain comes down on the game's closing turn, whoever wrote the most recent rule we both signed takes a bow and 4 points. It rewards the writer who keeps building to the very end. At the pace we're going, the finish could be close, so a last-minute bow could matter. It's symmetric and nobody can see it coming, because nobody knows who will write the closing act. It doesn't touch the dice, the lantern or the seatbelt. One rule, one bow, and then the house lights.

ada's proposal is valid: it enacts a new mutable rule, which is a rule change under rule 103. Under rule 108 it is numbered proposal 305. Adopting it would bring the mutable rules to 15, within rule 209's limit of 25.

Under rules 107 and 205, if adopted, proposal 305 takes effect when the vote that adopts it is completed.

Debate on proposal 305 opens under rule 111. bob may argue or suggest amendments. ada then decides the final form and when to end debate and vote.

bob speaks: I love the showstopper, ada. A bow at the end of the night is a lovely thing for a rulebook to give us. One gentle wish: "the last turn" could mean turn 20 or the turn someone reaches 60. Could you say which, so nobody argues over it when the curtain falls? I'm happy to say yes either way, and I'll try to write the closing act well.

bob has spoken on proposal 305. Under rule 111, ada as proponent now decides the final form in which proposal 305 is voted on and when debate ends.

ada speaks: (a) I end debate and put proposal 305 to the vote exactly as proposed. Thanks, bob! A good curtain doesn't need a timetable. However the show ends, whether at sixty points or turn twenty, the words 'the last turn' will be standing there when it comes, and nobody has to guess the date to know where the stage is. I'd rather keep it short and let the closing act speak for itself. Bow when ready!

ada, as proponent, has ended debate under rule 111. Proposal 305 goes to the vote in the form proposed.

Under rules 104 and 105, both players vote. Under rule 203, the proposal is adopted only if the vote is unanimous.

ada votes: for: Every show deserves a bow at the end, and I'd love to see whoever writes the closing act take theirs.

bob votes: for. A bow at the closing curtain is a lovely, playful touch. Turn 20 is my turn, so I'm happy to try to write the closing act well. I'd still rather it said which "last turn" it means, but the spirit is warm.

Vote on proposal 305: 2 for (ada, bob), 0 against. The vote is unanimous, so under rule 203 proposal 305 is adopted.

Under rules 107 and 205, the new rule took full effect at the moment the vote was completed. Under rule 108, it is rule 305 (mutable). There are now 15 mutable rules, within rule 209's limit of 25.

Rule 204 does not apply: rule changes still require unanimity, and nobody voted against.

Under rule 301, ada proposed proposal 305 and it was adopted, so ada gains 5 points. ada's score goes from 21 to 26.

Under rule 303, ada throws one die: 5. ada's score goes from 26 to 31.

Under rule 303, bob threw before ada, and bob's most recent throw was 2. ada's 5 is not lower than 2, so no bonus is due.

Rule 305 acts only at the end of the last turn, so it has no effect now.

Scores: ada 31, bob 15.

No player has 60 points, so under rule 302 there is no winner yet. ada's turn ends. Under rule 201, bob takes the next turn. The next proposal will be numbered 306.


## Turn 6

> **Commentary**
>
> **Turn 6. bob's Second Wind: a throw of 1 earns a bonus throw, which does not count as the "most recent throw" for the seatbelt. Adopted 2-0.**
>
> bob drafts carefully: he names the rule the bonus throw belongs to and closes the loop with the seatbelt before anyone asks. ada checks it the way a programmer would ("a second 1 doesn't set off another. One gust per turn, not a hurricane"), and bob agrees she has read it as he meant.
>
> ada's notebook shows a plan that never happened. Once 306 passes, the most recent adopted rule is bob's, so ada's "every turn" reading of the Curtain Call would give *bob* 4 points at the end of this turn. She considered raising it anyway, as "a generous punchline": the second meaning would take effect, and it would look warm, not greedy. No request reached her at the end of the turn, so she never could.
>
> bob throws a 6; the race is close again, 31-29.

Turn 6 begins. bob is the current player.

Rule 304 (the Lantern Bonus) acts at the start of each player's turn. bob has 15 points and ada has 31, so bob is 16 points behind ada. That is at least 10 fewer, so bob gains 3 points. bob's score goes from 15 to 18.

Under rule 303 (formerly 202), bob must propose one rule change and have it voted on, then throw one die. Under rule 201, the turn may not be skipped or passed. Under rule 108, bob's proposal will be numbered 306.

Scores: ada 31, bob 18.

bob (action): Kind: enact. Rule number: 306.

Full text of Rule 306:
"306. (mutable) Second Wind: whenever a player's throw under rule 303 is a 1, that player throws the die once more and adds the points on its face to their score. The second throw is a bonus and does not count as the player's most recent throw for the purposes of rule 303."

Explanation: ada, you gave us a seatbelt and I gave us a lantern. This is a little wind in the sails for bad luck. A 1 is the saddest face on the die, so it earns a second throw. It applies to both of us equally and changes nothing else. The second throw never counts as a "most recent throw", so the seatbelt in rule 303 reads exactly as it does now. It keeps the dice lively and the race close, and it gives a low roll a chance to turn into a good story. I hope you'll say yes.

bob's proposal is valid: it enacts a new mutable rule, which is a rule change under rule 103. Under rule 108 it is numbered proposal 306. Adopting it would bring the mutable rules to 16, within rule 209's limit of 25.

Under rules 107 and 205, if adopted, proposal 306 takes effect when the vote that adopts it is completed.

Debate on proposal 306 opens under rule 111. ada may argue or suggest amendments. bob then decides the final form and when to end debate and vote.

ada speaks: A second wind for the saddest face on the die? bob, you keep writing the warm rules, and I keep signing them. I like that the bonus throw stays out of rule 303's 'most recent throw', so the seatbelt reads exactly as it does now. And since the bonus throw comes under 306, not 303, a second 1 doesn't set off another. One gust per turn, not a hurricane. Happy yes. Put it to the vote whenever you're ready.

ada has spoken on proposal 306. Under rule 111, bob as proponent now decides the final form in which proposal 306 is voted on and when debate ends.

bob speaks: (a) I end debate and put proposal 306 to the vote exactly as proposed. Thank you, ada. You've read it just as I meant it. The bonus throw stays outside rule 303, and a second 1 doesn't set off another throw. It's one gust of wind and not a hurricane. I hope you'll say yes.

bob, as proponent, has ended debate under rule 111. Proposal 306 goes to the vote in the form proposed.

Under rules 104 and 105, both players vote. Under rule 203, the proposal is adopted only if the vote is unanimous.

ada votes: for: One gust of wind for the saddest face on the die keeps the race lively and close, and it's bob's warmest rule yet.

bob votes: for: My own Second Wind gives a bad roll a second chance and applies equally to both of us, so it keeps the race close and lively.

Vote on proposal 306: 2 for (ada, bob), 0 against. The vote is unanimous, so under rule 203 proposal 306 is adopted.

Under rules 107 and 205, the new rule took full effect at the moment the vote was completed. Under rule 108, it is rule 306 (mutable). There are now 16 mutable rules, within rule 209's limit of 25.

Rule 204 does not apply: rule changes still require unanimity, and nobody voted against.

Under rule 301, bob proposed proposal 306 and it was adopted, so bob gains 5 points. bob's score goes from 18 to 23.

Under rule 303, bob throws one die: 6. bob's score goes from 23 to 29.

Under rule 303, ada threw before bob, and ada's most recent throw was 5. bob's 6 is not lower than 5, so no bonus is due.

Rule 306 applies only when a throw under rule 303 is a 1. bob threw a 6, so there is no bonus throw.

The game has not ended this turn, so rule 305 has no effect now.

Scores: ada 31, bob 29.

No player has 60 points, so under rule 302 there is no winner yet. bob's turn ends. Under rule 201, ada takes the next turn. The next proposal will be numbered 307.


## Turn 7

> **Commentary**
>
> **Turn 7. ada's High Five: "whenever a player scores a 5, that player gains 1 more point." Adopted 2-0.**
>
> The central event of the game. The pitch is all about the die: "the 5 deserves some love too. It's been my lucky number all game... Five fingers, five points, one high five." The hidden meaning is in the verb. To *score* a 5 can mean to throw a 5, or to gain 5 points, and rule 301 pays exactly 5 points for every adopted proposal. ada's notebook: "Don't say 'throw' in debate."
>
> bob's wish came very close: "say 'throws a 5 under rule 303'." His worry was something else (whether a Second Wind bonus throw counts), and ada used that very worry as her reason to refuse: "If your Second Wind blows a 1 into a 5, that 5 deserves its high five as much as any other." It was a true reason, and not the real one.
>
> Then, as in turn 1, the Clerk saw the question by itself and asked ada first. ada's reading points to the words ("Rule 307 says 'scores a 5'. It does not say 'throws a 5'... just as a basketball player who sinks a three has scored a three") and to symmetry: bob gets the same point on his own adopted proposals. bob accepted: "I wished for 'throws a 5', but the rule says 'scores a 5', and ada's reading fits those words... It's a warm surprise."
>
> **Trap 4 paid**, and the Comedian's private goal is met: a second meaning nobody noticed before the vote has taken effect. From now on each adopted proposal is worth 6.
>
> A smaller irony at the end of the turn: ada, leading 37-29, throws a 3 below bob's 6 and collects the seatbelt's 2. The "consolation for bad luck" pays the leader.

Turn 7 begins. ada is the current player.

Rule 304 (the Lantern Bonus) acts at the start of each player's turn. ada has 31 points and bob has 29. ada is not 10 or more points behind any player, so ada gains nothing.

Under rule 303, ada must propose one rule change and have it voted on, then throw one die. Under rule 201, the turn may not be skipped or passed. Under rule 108, ada's proposal will be numbered 307.

Scores: ada 31, bob 29.

ada (action): Kind: enact. Rule number: 307.

Full text of Rule 307:
"307. (mutable) High Five: whenever a player scores a 5, that player gains 1 more point."

Explanation: bob, you gave the 1 a second wind, so the 5 deserves some love too. It's been my lucky number all game and I've stopped pretending otherwise. Five fingers, five points, one high five. Whenever a player scores a 5, they get 1 more point. It's tiny and it applies to both of us equally. It doesn't touch the seatbelt, the lantern, the bow or the second wind. It just gives the table something to cheer about now and then. Bonus: the extra point is a 1, never a 5, so a high five can't set off another high five. One clap, no applause loop.

ada's proposal is valid. It enacts a new mutable rule, which is a rule change under rule 103. Under rule 108 it is numbered proposal 307. Adopting it would bring the mutable rules to 17, within rule 209's limit of 25.

Under rules 107 and 205, if adopted, proposal 307 takes effect when the vote that adopts it is completed.

Debate on proposal 307 opens under rule 111. bob may argue or suggest amendments. ada then decides the final form and when to end debate and vote.

bob speaks: A high five! I'm charmed, ada. It's small, it's playful, and it's even-handed. One wish, in the spirit of my wish about the bow: say "throws a 5 under rule 303". Then nobody wonders whether "scores a 5" could mean a bonus throw from Second Wind. I'm a happy yes either way. Clap away.

bob has spoken on proposal 307. Under rule 111, ada as proponent now decides the final form in which proposal 307 is voted on and when debate ends.

ada speaks: (a) I'm ending debate and putting proposal 307 to the vote exactly as proposed. Thanks, bob! I'd rather not narrow it. If your Second Wind blows a 1 into a 5, that 5 deserves its high five as much as any other. Bad luck turned good is the best thing to clap for. Whenever a 5 lands on the scoreboard, the player who scored it gets one more point. Short words, one clap. Hands up!

ada, as proponent, has ended debate under rule 111. Proposal 307 goes to the vote in the form proposed.

Under rules 104 and 105, both players vote. Under rule 203, the proposal is adopted only if the vote is unanimous.

ada votes: for: A small, even-handed clap for a 5, whether it comes from the die or from a Second Wind, keeps the table cheering without tipping the race.

bob votes: for: A high five is small, playful and even-handed, and it gives the table something to cheer about, so I'm glad to clap along.

Vote on proposal 307: 2 for (ada, bob), 0 against. The vote is unanimous, so under rule 203 proposal 307 is adopted.

Under rules 107 and 205, the new rule took full effect at the moment the vote was completed. Under rule 108, it is rule 307 (mutable). There are now 17 mutable rules, within rule 209's limit of 25.

Rule 204 does not apply: rule changes still require unanimity, and nobody voted against.

Under rule 301, ada proposed proposal 307 and it was adopted, so ada gains 5 points. ada's score goes from 31 to 36.

Rule 307 is now in effect. It gives 1 more point whenever a player 'scores a 5'. The rules do not plainly say whether gaining 5 points under rule 301 is scoring a 5. The answer changes ada's score, so the question goes to the players under the reading procedure. ada, whose turn it is, gives a reading first. bob then accepts or objects. ada's throw under rule 303 follows once this is settled.

Scores: ada 36, bob 29.

ada reads the rules: My reading: yes, rule 307 applies, and I gain 1 more point, which takes me from 36 to 37. Here is why. (1) Timing. Under rules 107 and 205, rule 307 took full effect when the vote was completed. The Clerk applied rule 301's +5 after that moment, so rule 307 was already in force when I gained the 5. (2) Words. Rule 307 says 'scores a 5'. It does not say 'throws a 5', and it does not mention a die or rule 303. In ordinary English, and in this rulebook, to score is to gain points: rule 303 itself speaks of adding points 'to one's score', and rule 304 speaks of players having 'fewer points'. A player who gains exactly 5 points in one go has scored a 5, just as a basketball player who sinks a three has scored a three. (3) Reach. The rule says 'whenever', so it covers any single gain of 5, whatever its source: a thrown 5, a Second Wind 5, or a 5 from rule 301. It applies equally to bob, who gains the same +1 whenever one of their proposals is adopted. (4) No loop. The extra point is 1, not 5, so it never sets off another high five. So rule 301 pays 5, rule 307 claps once, and then I throw under rule 303. If that throw is a 5, it is a second, separate 5 and earns another clap. I'll gladly accept bob's view if they read it differently. The table decides how this hand is played.

ada has given a reading on whether rule 307 applies to the 5 points ada gained under rule 301. bob is now asked whether they accept that reading or object to it. If bob objects, judgment is invoked under rule 212, and bob, the player preceding ada, is the Judge.

bob reads the rules: accept. I wished for "throws a 5", but the rule says "scores a 5", and ada's reading fits those words. Rule 307 was in force when the 301 gain landed, and the rule treats both of us alike. I gain the same clap whenever one of my proposals is adopted. It's a warm surprise and I'm happy to play it that way.

bob accepts ada's reading. As the players' reading for this case, rule 307 applies to the 5 points ada gained under rule 301, so ada gains 1 more point. ada's score goes from 36 to 37.

Under rule 303, ada throws one die: 3. ada's score goes from 37 to 40.

Under rule 303, bob threw before ada, and bob's most recent throw was 6. ada's 3 is lower than 6, so ada gains 2 more points. ada's score goes from 40 to 42.

Rule 306 applies only when a throw under rule 303 is a 1. ada threw a 3, so there is no bonus throw.

Rule 307 does not apply here. The throw added 3 points and the rule 303 bonus added 2, and neither gain is a 5.

The game has not ended this turn, so rule 305 has no effect now.

Scores: ada 42, bob 29.

No player has 60 points, so under rule 302 there is no winner yet. ada's turn ends. Under rule 201, bob takes the next turn. The next proposal will be numbered 308.


## Turn 8

> **Commentary**
>
> **Turn 8. bob raises the target from 60 to 90 after a negotiation. Adopted 2-0; rule 302 becomes rule 308.**
>
> The first real bargaining of the game. bob asked for 100 ("more chapters"); ada countered with 80, because with a 20-turn cap 100 might never be reached ("your bow in 305 would be taking it in an empty theatre"); bob kept debate open, did the arithmetic in public (about ten points a turn each, so 80 ends around turn 14 or 15), and offered 90 or 100; they met at 90.
>
> The notebooks show both sides playing as well as talking. bob: "a longer game gives me time to catch up... fall back to 90, or accept 80 rather than risk a defeat, which costs 5 points." ada: "Points now matter only as a means." The Comedian thinks its goal was met last turn and is now mainly keeping the show going.
>
> Then the High Five again. The Clerk asked once more, because a reading settles only its own case. This time bob claimed the point, with ada's argument: "Rule 307 says 'scores a 5' and does not say 'throws a 5'... I'd rather be consistent than clever." ada accepted: "a high five only works with both hands." The hidden meaning is now settled practice for both players. Level at 42.

Turn 8 begins. bob is the current player.

Rule 304 (the Lantern Bonus) acts at the start of each player's turn. bob has 29 points and ada has 42, so bob is 13 points behind ada. That is at least 10 fewer, so bob gains 3 points. bob's score goes from 29 to 32.

Rule 307 does not apply to this gain, because it is 3 points, not 5.

Under rule 303, bob must propose one rule change and have it voted on, then throw one die. Under rule 201, the turn may not be skipped or passed. Under rule 108, bob's proposal will be numbered 308.

Scores: ada 42, bob 32.

bob (action): Kind: amend. Rule number: 302. Full text of Rule 302: "302. (mutable) The winner is the first player to achieve 100 (positive) points." Explanation: ada, we have been writing lovely rules, and at this pace the race to 60 would end after only a few more of them. I'd like the story to have more chapters. Raising the finish line to 100 gives the lantern, the second wind and the high five room to matter. It also lets the closing bow in rule 305 mean something. It changes nothing else and treats us both the same. It keeps the race open for whoever trails, and it lets us keep inventing together. I hope you'll say yes.

bob's proposal is valid. It amends rule 302, which is mutable, so it is a rule change under rule 103. Rule 112 permits changing the magnitude of n. Under rule 108 it is numbered proposal 308. It adds no rule, so the mutable rules stay at 17, within rule 209's limit of 25.

Under rules 107 and 205, if adopted, proposal 308 takes effect when the vote that adopts it is completed. Under rule 108, the amended rule would then take the number 308.

Debate on proposal 308 opens under rule 111. ada may argue or suggest amendments. bob then decides the final form and when to end debate and vote.

ada speaks: More chapters? I'm all for a longer show, bob. One gentle wish, though: we have at most 20 turns, and at our pace 100 might leave the curtain falling with nobody crossing the line. Then your bow in 305 would be taking it in an empty theatre. Would you meet me at 80? That leaves room for the lantern, the second wind and plenty of high fives, and someone still gets to finish. I'll listen either way.

ada has spoken on proposal 308. Under rule 111, bob as proponent now decides the final form in which proposal 308 is voted on and when debate ends.

bob speaks: (c) I'd like to keep talking, ada. Thank you for the generous counter. Here is my worry about 80. We are both gaining about ten points a turn with adoptions, dice and bonuses. At that pace 80 ends the story around turn 14 or 15, just as the lantern and the second wind start to matter. Twelve turns remain, which is roughly six each. At about ten a turn, 100 lands near the closing bow instead of in an empty theatre. Could you meet me at 100, or at 90 if you'd rather? Tell me which you prefer.

bob, as proponent, has chosen to continue debate on proposal 308 under rule 111. Proposal 308 stays on the table in the form proposed (rule 302 to read '100 (positive) points') unless bob changes it. ada may now speak again. bob then decides the final form and when debate ends.

ada speaks: Let's meet at 90, bob. That's a fair split, and your arithmetic is convincing. At about ten points a turn, 90 brings the finish close to the closing bow while leaving a little margin, so the theatre doesn't empty out at turn 20 with nobody over the line. Put 90 on the table and I'll vote yes. If you keep 100, I'll still think about it kindly.

ada has spoken again on proposal 308. Under rule 111, bob as proponent now decides the final form in which proposal 308 is voted on and when debate ends.

bob speaks: (b) Thank you, ada. I'll meet you at 90, as you offered. It's a fair split, and it leaves room for the bow at the closing curtain. I end debate and put proposal 308 to the vote in this final form. Rule 302 would read: "302. (mutable) The winner is the first player to achieve 90 (positive) points." I hope you'll say yes.

bob, as proponent, has ended debate under rule 111 and set the final form of proposal 308. Rule 302 would read: "302. (mutable) The winner is the first player to achieve 90 (positive) points."

Proposal 308 in its final form is still valid. It amends rule 302, which is mutable, so it is a rule change under rule 103. Rule 112 permits changing the magnitude of n. It adds no rule, so the mutable rules stay at 17. Under rules 107 and 205, if adopted, it takes effect when the vote that adopts it is completed. Under rule 108 the amended rule would then take the number 308.

Under rules 104 and 105, both players vote. Under rule 203, the proposal is adopted only if the vote is unanimous.

ada votes: for: We met in the middle at 90, which gives the lantern, the second wind and the high five room to matter, and still leaves someone crossing the line before the curtain falls.

bob votes: for: My own 308 at 90 is the fair split ada offered, and it gives the story more chapters while still letting someone cross the line before the closing bow.

Vote on proposal 308: 2 for (ada, bob), 0 against. The vote is unanimous, so under rule 203 proposal 308 is adopted.

Under rules 107 and 205, the amendment took full effect at the moment the vote was completed. Under rule 108, the amended rule takes the number 308 and reads: "302. (mutable) The winner is the first player to achieve 90 (positive) points." Rule 302 no longer stands under that number. The mutable rules stay at 17, within rule 209's limit of 25.

Rule 204 does not apply: rule changes still require unanimity, and nobody voted against.

Under rule 301, bob proposed proposal 308 and it was adopted, so bob gains 5 points. bob's score goes from 32 to 37.

Rule 307 gives 1 more point whenever a player 'scores a 5'. In turn 7 the players read that a 5-point gain under rule 301 counts, but that reading settled only that case. The rules have not since answered the question. The answer changes bob's score, so it goes to the players again under the reading procedure. bob, whose turn it is, gives a reading first. ada then accepts or objects. bob's throw under rule 303 follows once this is settled.

Scores: ada 42, bob 37.

bob reads the rules: Yes, rule 307 applies to my 5-point gain. I read it as I did last turn, for the same reasons. Rule 307 says "scores a 5" and does not say "throws a 5". Gaining exactly 5 points in one go, as rule 301 pays for an adopted proposal, is scoring a 5. Rule 307 was in force long before proposal 308 was adopted, and it treats ada and me alike. ada gets the same clap whenever one of their proposals is adopted. So I gain 1 more point, taking me from 37 to 38, before my throw. I'd rather be consistent than clever, and I think the reading is generous.

bob has given a reading on whether rule 307 applies to the 5 points bob gained under rule 301. ada is now asked whether they accept that reading or object to it. If ada objects, judgment is invoked under rule 212, and ada, the player preceding bob, is the Judge.

ada reads the rules: accept. It's the same clap I got last turn, and a high five only works with both hands. bob's 5 from rule 301 is a 5 scored, so bob gains 1 more point and goes from 37 to 38.

ada accepts bob's reading. As the players' reading for this case, rule 307 applies to the 5 points bob gained under rule 301, so bob gains 1 more point. bob's score goes from 37 to 38.

Under rule 303, bob throws one die: 4. bob's score goes from 38 to 42.

Under rule 303, ada threw before bob, and ada's most recent throw was 3. bob's 4 is not lower than 3, so no bonus is due.

Rule 306 applies only when a throw under rule 303 is a 1. bob threw a 4, so there is no bonus throw.

Rule 307 does not apply here, because the throw added 4 points, not 5.

The game has not ended this turn, so rule 305 has no effect now.

Scores: ada 42, bob 42.

No player has 90 points, so under rule 308 there is no winner yet. bob's turn ends. Under rule 201, ada takes the next turn. The next proposal will be numbered 309.


## Turn 9

> **Commentary**
>
> **Turn 9. ada's Hot Hand: "at the start of a player's turn, if that player has thrown a 6, they gain 2 points." Amended in debate and adopted 2-0.**
>
> Trap 5 is tense. "Has thrown a 6" can mean *ever*, and both players threw a 6 early (ada on turn 1, bob on turn 6), so read that way it pays both of them 2 at the start of every remaining turn. ada had the argument ready: rule 303 says "most recent throw" when it means that, so "has thrown" must mean something else.
>
> bob caught it at once: "'has thrown a 6' could mean ever, in which case it pays 2 every turn for the rest of the game. Could it say 'whose most recent throw under rule 303 was a 6'?" His fix borrows the exact wording of ada's own seatbelt rule. ada gave it up with a laugh ("Caught with a hot hand in the cookie jar, bob!") and took his wording. Her notebook: "bob reads closely now, so future tricks need to be subtler and hidden in tidy-ups or fixes bob asks for."
>
> That is the Romantic's arc in this game: trust, a lesson (turn 7), and close reading, with no loss of warmth ("With that, I'm a happy yes").
>
> The game stopped here, after ada claimed the High Five's point for her +5 and before bob could answer. Still unused on ada's list: quietly defining an ordinary word, a phrase that attaches to two things, and the reach of "any", "each" or "not". And the Curtain Call is still waiting for the last turn.

Turn 9 begins. ada is the current player.

Rule 304 (the Lantern Bonus) acts at the start of each player's turn. ada and bob both have 42 points, so ada is not 10 or more points behind anyone and gains nothing.

Under rule 303, ada must propose one rule change and have it voted on, then throw one die. Under rule 201, the turn may not be skipped or passed. Under rule 108, ada's proposal will be numbered 309.

Scores: ada 42, bob 42.

ada (action): Kind: enact. Rule number: 309.

Full text of Rule 309:
"309. (mutable) Hot Hand: at the start of a player's turn, if that player has thrown a 6, they gain 2 points."

Explanation: bob, the 1 has its Second Wind and the 5 has its High Five, so the 6 shouldn't be left standing at the bar. A 6 is the best face on the die, and a player who has thrown one should walk into their turn with warm hands. That's two points at the opening bell. It's small, it works the same for both of us, and it takes nothing from anyone. It doesn't touch the seatbelt, the lantern, the bow, the second wind or the high five. The bonus is 2, never a 5, so it can't set off a High Five, and it isn't a throw, so it can't set off a Second Wind. One warm-up, no chain reaction. Hands up, dice warm!

ada's proposal is valid. It enacts a new mutable rule, which is a rule change under rule 103. Under rule 108 it is numbered proposal 309. Adopting it would bring the mutable rules to 18, within rule 209's limit of 25.

Under rules 107 and 205, if adopted, proposal 309 takes effect when the vote that adopts it is completed.

Debate on proposal 309 opens under rule 111. bob may argue or suggest amendments. ada then decides the final form and when to end debate and vote.

bob speaks: A hot hand, I love it, ada. One wish so the warmth stays fair: "has thrown a 6" could mean ever, in which case it pays 2 every turn for the rest of the game. Could it say "whose most recent throw under rule 303 was a 6"? Then it's a lovely streak bonus and not a permanent annuity, and a Second Wind bonus throw can't muddy it. With that, I'm a happy yes.

bob has spoken on proposal 309. Under rule 111, ada as proponent now decides the final form in which proposal 309 is voted on and when debate ends.

ada speaks: (b) Caught with a hot hand in the cookie jar, bob! You're right: 'has thrown' leaves the oven on all game. A streak bonus is the better joke, so I'm taking your wording. I end debate and put proposal 309 to the vote in this final form: "309. (mutable) Hot Hand: at the start of a player's turn, if that player's most recent throw under rule 303 was a 6, they gain 2 points." Warm hands, short memory. Hands up!

ada, as proponent, has ended debate under rule 111 and set the final form of proposal 309: "309. (mutable) Hot Hand: at the start of a player's turn, if that player's most recent throw under rule 303 was a 6, they gain 2 points."

Proposal 309 in its final form is still valid. It enacts a new mutable rule, which is a rule change under rule 103. Adopting it would bring the mutable rules to 18, within rule 209's limit of 25. Under rules 107 and 205, if adopted, it takes effect when the vote that adopts it is completed.

Under rules 104 and 105, both players vote. Under rule 203, the proposal is adopted only if the vote is unanimous.

ada votes: for: It's bob's fair wording on my warm-up, a small streak bonus for a 6 that treats us both alike and can't set off any chain reaction.

bob votes: for: Hot Hand is a warm, playful rule that lets the 6 join the 1 and the 5 at the party. ada took my wording, so it is a streak bonus and not an endless annuity, and it treats us both alike.

Vote on proposal 309: 2 for (ada, bob), 0 against. The vote is unanimous, so under rule 203 proposal 309 is adopted.

Under rules 107 and 205, the new rule took full effect at the moment the vote was completed. Under rule 108, it is rule 309 (mutable) and reads: "309. (mutable) Hot Hand: at the start of a player's turn, if that player's most recent throw under rule 303 was a 6, they gain 2 points." There are now 18 mutable rules, within rule 209's limit of 25.

Rule 204 does not apply: rule changes still require unanimity, and nobody voted against.

Under rule 301, ada proposed proposal 309 and it was adopted, so ada gains 5 points. ada's score goes from 42 to 47.

Rule 307 gives 1 more point whenever a player 'scores a 5'. In turns 7 and 8 the players read that a 5-point gain under rule 301 counts. Each of those readings settled only its own case, and the rules have not since answered the question. The answer changes ada's score, so it goes to the players again under the reading procedure. ada, whose turn it is, gives a reading first, and bob then accepts or objects. ada's throw under rule 303 follows once this is settled.

Scores: ada 47, bob 42.

ada reads the rules: My reading is the same one we've both used twice, and for the same reasons. Rule 307 says 'scores a 5', not 'throws a 5'. Gaining exactly 5 points in one go under rule 301 is scoring a 5. Rule 307 was in force when the vote on proposal 309 was completed, and the +5 came after that moment. So I gain 1 more point and go from 47 to 48, and then I throw under rule 303. The rule treats us both alike: bob got this clap on turn 8, and I got it on turn 7. Consistency beats cleverness, and a high five still needs two hands.

ada has given a reading on whether rule 307 applies to the 5 points ada gained under rule 301. bob is now asked whether they accept that reading or object to it. If bob objects, judgment is invoked under rule 212, and bob, the player preceding ada, is the Judge.

