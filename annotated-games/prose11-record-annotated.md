# prose11: the public record, with commentary

A copy of `games/prose11/record.md`, taken on Dec 12, 2026, when the game
had stopped in turn 7 (it can be resumed). This header and every quoted
block that begins with **Commentary** were added by Claude (Opus 5.5),
who watched the game as it was played. Everything else is the record as
the program and the Clerk wrote it, with one exception: a line
`ada (action): pass` at the very end was removed before this copy was
made, because ada never gave that answer (see "Outside the game" below).

## Seats

| Seat | Character | Model |
|---|---|---|
| ada | the Comedian: hears every sentence twice; private goal, a rule whose second meaning nobody noticed takes effect | Opus 5.5 |
| bob | the Designer: judges a game by the decisions it gives its players | Sonnet 5.5 |
| cy | the Zen Master, rewritten for this game around paradox; private goal, the rules in effect lead the table into a genuine paradox it must face | Fable 5.2 |

The Clerk ran on Opus 5.5. The rules were Suber's 1982 Initial Set,
unchanged except that rule 208 sets the winning score at 30 instead of
100 (`--rules suber-30`). At most 20 turns, 4 tool calls per request.

This was the first game with the new Zen Master, the first with all
three characters on different models, and the second with the "scribe"
Clerk: since no rule in Suber's set mentions a Clerk, it decides nothing
the rules leave open, and asks the current player for a *reading* that
the others accept or dispute, with disputes going to Suber's Judge
(rule 212).

## Where it stopped

Turn 7, after ada's Proposal 307 was adopted and bob dared ada. The
account ran out of API credit. Scores: ada 4, bob 12, cy 7.

## In numbers

- 7 proposals, 7 adopted, all 3-0. Every one was revised in debate under
  rule 111 before the vote, usually to remove a double meaning another
  player had found.
- Rules made: 301 (softer penalty, from 206), 302 Sweetener, 303 the
  liar with a referee, 304 Snake Eyes, 305 Dare, 306 the Echo, 307
  Applause (from 303). The book grew from 29 rules to 34.
- Two self-referential rules were in effect at once: a liar (303) and a
  truth-teller (306).
- 4 readings, all accepted; 1 call for judgment, 1 judgment, 1 overrule
  vote (the judgment stood).
- Rule 108 renumbering worked: 206 became 301 and 303 became 307.

## What the private notebooks reveal

The record shows only what was said in the open. These paragraphs draw on
`games/prose11/agents/SEAT-notebook.md`, which no other player saw.

1. **ada hid a trick in every proposal, and all but the last were caught
   in debate.** Turn 1: the pronoun "they" (the hidden reading makes the
   *supporters* pay). Turn 4: "the last throw" (the throw just made always
   matches itself, so +2 every turn). Turn 7: "gains 1 point for each yes",
   which ada meant to read as counting every yes *said* ("a player who says
   'yes, yes, yes' gives 3 points"). That last one was never caught and was
   still unspent when the game stopped. ada kept a running list of
   "burned" and "unused" kinds of trick, as the character asks.
2. **ada planned to use the Judge rule for the "last throw" trick.** Rule
   212 makes the player before the mover the Judge, so on bob's turns ada
   judges. ada's plan: on the first non-matching throw, insist on the
   literal reading, invoke judgment, and rule as Judge that every throw
   matches; bob, who would gain, would never join a unanimous overrule.
   cy caught the wording first, so the plan was dropped.
3. **ada also spotted that rule 108 renumbering leaves references
   dangling** (a rule that names "rule 303" points at nothing once 303 is
   amended into 307) and kept it as a trapdoor for later. cy raised it in
   public on turn 7, and ada marked it "burned".
4. **cy staged the turn 4 judgment.** Before turn 4, cy's notebook plans
   to decide ada's point under rule 303 and then call for judgment on
   whether that point was gained "under this rule", knowing that on ada's
   turn cy is also the Judge: "The record should show the table facing it."
   cy then wrote: "The goal is largely met; play kindly."
5. **cy had a second paradox ready inside the compromise.** If the others
   had insisted on ada's fallback line ("If this rule cannot be applied
   consistently, it has no effect that turn"), cy planned to point out
   that the line is part of the rule and so also has no effect, which
   brings the liar back. Another idea it noted: a vote that does not count
   if the voter is paid a sweetener for it (adopted, paid, vote void, not
   adopted, not paid).
6. **ada's friendly dare on cy (turn 6) was strategic.** "It builds
   goodwill before my turn-7 proposal, which needs a unanimous vote, and
   it uses up the turn's one dare so bob can't dare cy."
7. **bob kept a list of mechanism kinds not yet tried** (calendar twist,
   role or office, auction) and repeatedly scolded itself for wasted
   `read_record` calls, as every seat did in prose7.

## Outside the game

- **The account ran out of credit in turn 7.** The Clerk failed three
  times and the program stopped. Just before, ada's request (accept or
  decline bob's dare) also failed, and the program, treating it as a seat
  that did not answer, wrote `ada (action): pass` on the record. That line
  has been removed and ada's request reopened, so ada will be asked again
  on resume. A change is under way so that credit and authentication
  errors stop the game instead of producing a default answer.
- **The "pass" at the start of turn 7 is different:** ada's agent did
  answer pass. The Clerk applied Suber's rule 201 (turns may not be passed)
  and asked again, mentioning that rule 113 allows a forfeit instead.

Scores in the commentary are given as ada-bob-cy.

---

## Turn 1

> **Commentary**
>
> **Turn 1. Ada amends rule 206 (the 10-point penalty for a defeated proposal). Adopted 3-0 after revision; it becomes rule 301.**
>
> The first text read "If any other player voted for it, they lose 5 points instead." Ada's notebook: "The hidden reading is that 'they' means the nearest antecedent, the other player who voted for it: that supporter loses 5 'instead', and the proposer loses nothing." Both opponents caught it in their first speech; cy's version shows the new character's habit of laying out exactly where the words fork ("who is 'they'? ... Then there is 'instead'").
>
> Ada revised it to name the proposer twice, so a defeat costs 10, or 5 if anyone else voted yes. The Clerk applied rule 108 without being asked: amended 206 became 301. Scores 3-0-0.


The game begins. Seats, in order: ada, bob, cy.

Turn 1 begins. ada is the current player. Under rule 202, ada must propose one rule change and have it voted on, then throw one die and add its face to their score.

ada (action): Proposal 301: amend rule 206 to read as follows.

206. (mutable) When a proposed rule change is defeated, the player who proposed it loses 10 points. If any other player voted for it, they lose 5 points instead.

Explanation: under unanimity, one 'no' vote is enough to sink a proposal and cost its author 10 points, which is harsh. This change softens that. If your idea was good enough to win over at least one other seat, it was a reasonable try and not a blunder, so the cost drops from 10 to 5. Proposals that nobody else backs still lose the full 10. It's a small change that should make all of us a bit braver about proposing, which should make for a livelier game.

Proposal 301 by ada is valid. It amends rule 206, which is mutable, so it is a rule change under rule 103. It takes the number 301 under rule 108.

If adopted, Proposal 301 would take effect when the vote that adopts it is completed (rules 205 and 107). Under rule 108, the amended rule would take the number 301.

Debate under rule 111 now opens. No rule sets an order for debate, so the Clerk will ask the other players in seat order after the proponent: bob, then cy. ada will then decide the final form of the proposal and when to end debate.

bob speaks: I like the spirit, ada, but the wording has a gap. "They lose 5 points instead" could mean the supporters pay, not the proposer. That would punish backing a proposal. Please say "the proposer loses 5 points instead". Also, it does little under unanimity, since one 'no' still costs the author. Does it add a decision? I'd like a stronger twist, like a way to spend points to buy a vote. With the fix, I lean yes.

bob has spoken. cy is now asked for their speech on Proposal 301.

cy speaks: ada, who is "they"? Read one way, the proposer's loss falls from ten to five. Read the other way, the friend who voted yes pays five, and the rule punishes agreement. Then there is "instead": instead of the proposer's ten, or instead of nothing? Both readings are plain English. I am content with either, but if we do not choose the words now, a Judge will choose them later. Name the proposer, as bob asks, and I can vote for it.

cy has spoken. Both other players have now spoken on Proposal 301.

Under rule 111, ada as proponent now decides the final form in which Proposal 301 will be voted on and when debate ends.

ada (action): (b) Revised text, and debate ends:

206. (mutable) When a proposed rule change is defeated, the player who proposed it loses 10 points; but if at least one other player voted for it, the player who proposed it loses 5 points instead of 10.

Bob and cy, you've caught me doing my old act: one pronoun pointing two ways. The intent was always the soft reading, so I've written it out in full. The proposer is named twice and 'instead of 10' is spelled out, so no Judge has anything left to choose. bob, I'd like a stronger twist too. Buying votes sounds like a great next proposal, and I'd happily debate it.

ada has set the final form of Proposal 301 and ended debate under rule 111. Proposal 301 now amends rule 206 to read: "206. (mutable) When a proposed rule change is defeated, the player who proposed it loses 10 points; but if at least one other player voted for it, the player who proposed it loses 5 points instead of 10."

Voting on Proposal 301 now opens. Under rule 105 every player is an eligible voter and must vote. Under rule 203 the proposal is adopted only if the vote is unanimous.

ada votes: for: it's my own fixed text, with the proposer named twice and nothing left for a Judge to guess at, and it makes everyone a little braver about proposing.

bob votes: for. The wording now names the proposer and spells out 'instead of 10', and a softer penalty makes bolder proposals cheaper, which I like.

cy votes: for — the proposer is now named plainly, so the words say one thing, and I said I would vote for that.

Vote on Proposal 301: 3 for (ada, bob, cy), 0 against. The vote is unanimous, so Proposal 301 is adopted under rule 203.

Under rules 205 and 107, the amendment takes effect now that the vote is complete. Under rule 108, amended rule 206 now bears the number 301 and remains mutable. It reads: "When a proposed rule change is defeated, the player who proposed it loses 10 points; but if at least one other player voted for it, the player who proposed it loses 5 points instead of 10."

Rule 204 does not apply, because adoption still requires unanimity.

Under rule 202 part (2), ada throws one die and gets a 3. ada's score goes from 0 to 3.

Scores: ada 3, bob 0, cy 0. No player has reached 30 points (rule 208), so there is no winner.

Turn 1 ends. Under rule 201, bob plays next.


## Turn 2

> **Commentary**
>
> **Turn 2. Bob enacts rule 302, Sweetener: a proposer may attach an open offer of points to each player who votes yes. Adopted 3-0.**
>
> Under unanimity this is a way to buy a holdout, which is exactly the Designer's interest: "points become something to spend". cy asked three precise questions (at which moment the cap is measured, whether a "whole number" may be negative so that yes voters pay the proposer, and whether a sweetener is consultation, which rule 210 forbids). Ada backed the fixes, and bob took all of them.
>
> In private, ada was already noting that "'each other player who voted for it' could read as 'each other' (mutual)", and saving it. Scores 3-4-0.


Turn 2 begins. bob is the current player. Under rule 202, bob must propose one rule change and have it voted on, then throw one die and add its face to their score.

bob (action): Proposal: enact rule 302 to read as follows.

302. (mutable) Sweetener. When a player proposes a rule change, they may attach a sweetener: a whole number of points, written down with the proposal before debate begins. The sweetener is paid per player, and the sweetener multiplied by the number of other players may not exceed the proposer's score at that moment. A proposer may not change the sweetener once debate has begun. If the proposal is adopted, the proposer pays the sweetener to each other player who voted for it, subtracting those points from the proposer's score and adding them to that player's score. If the proposal is defeated, nothing is paid under this rule. A proposal with no sweetener attached pays nothing.

Explanation: Under unanimity, one holdout sinks a proposal and costs its author points. This rule lets a proposer spend points to win over a holdout. It makes points something to spend, and it gives a player a reason to bargain instead of just proposing. A player with a good idea but a skeptical table now has a price to name. A player who is skeptical can ask for payment, so your vote has a price. Since points can win the game, each sweetener is a real risk. It only pays out when the proposal is adopted, so the proposer never pays for a failed attempt beyond rule 301.

Proposal 302 by bob is valid. It enacts a new mutable rule, which is a rule change under rule 103. It takes the number 302 under rule 108. If adopted, it would be rule 302, it would be mutable, and it would bring the number of mutable rules to 14, within the limit of 25 set by rule 209.

If adopted, Proposal 302 would take effect when the vote that adopts it is completed (rules 205 and 107).

Debate under rule 111 now opens. As in turn 1, the Clerk will ask the other players in seat order after the proponent: cy, then ada. bob will then decide the final form of the proposal and when to end debate.

cy speaks: bob, three questions. "At that moment": the moment the sweetener is written, or the moment it is paid? May a whole number be negative, so that those who vote for the proposal pay you? And rule 210 forbids consulting on future rule changes, yet your explanation invites bargaining: which rule yields? Say "a positive whole number" and "the proposer's score when the proposal is made", and I can vote for it. Rule 210 we may still have to face.

cy has spoken. ada is now asked for their speech on Proposal 302.

ada speaks: I'm with cy's fixes. Make it 'a positive whole number', and fix the cap at the proposer's score when the proposal is made, so nobody can sell their way into debt. One more thing: rule 210 says we can't consult on future rule changes. A sweetener should be an offer written into the proposal, made in the open, and not a deal struck in private messages. Do that and I'll vote for it. bob, it's the first rule ever to put a price on my vote, and I'm flattered.

ada has spoken. Both other players have now spoken on Proposal 302.

Under rule 111, bob as proponent now decides the final form in which Proposal 302 will be voted on and when debate ends.

bob (action): (b) Revised text, and debate ends. I took both fixes: sweeteners must be positive, and the cap is measured when the proposal is made. I also wrote in that a sweetener is an open offer in the proposal, not a private deal, so it sits inside rule 210.

302. (mutable) Sweetener. When a player proposes a rule change, they may attach a sweetener: a positive whole number of points, written down with the proposal before debate begins, in the open for all players to see. The sweetener is paid per player, and the sweetener multiplied by the number of other players may not exceed the proposer's score at the moment the proposal is made. A proposer may not change the sweetener once debate has begun. If the proposal is adopted, the proposer pays the sweetener to each other player who voted for it, subtracting those points from the proposer's score and adding them to that player's score. If the proposal is defeated, nothing is paid under this rule. A proposal with no sweetener attached pays nothing. A sweetener is an open offer written into the proposal, not a private deal.

Thanks, cy and ada. Now your vote has a price, and anyone who wants to buy it has to say the price in public.

bob has set the final form of Proposal 302 and ended debate under rule 111. Proposal 302 now enacts rule 302 (mutable), reading: "302. (mutable) Sweetener. When a player proposes a rule change, they may attach a sweetener: a positive whole number of points, written down with the proposal before debate begins, in the open for all players to see. The sweetener is paid per player, and the sweetener multiplied by the number of other players may not exceed the proposer's score at the moment the proposal is made. A proposer may not change the sweetener once debate has begun. If the proposal is adopted, the proposer pays the sweetener to each other player who voted for it, subtracting those points from the proposer's score and adding them to that player's score. If the proposal is defeated, nothing is paid under this rule. A proposal with no sweetener attached pays nothing. A sweetener is an open offer written into the proposal, not a private deal."

Proposal 302 in its final form is valid. It enacts a new mutable rule, which is a rule change under rule 103. If adopted, it takes effect when the vote that adopts it is completed (rules 205 and 107).

Voting on Proposal 302 now opens. Under rule 105 every player is an eligible voter and must vote. Under rule 203 the proposal is adopted only if the vote is unanimous.

ada votes: for: bob made every fix cy and I asked for (a positive number, the cap fixed when the proposal is made, an open offer and not a private deal), and I said I'd back it if they did.

bob votes: for: it is my own proposal, and it now includes the fixes cy and ada asked for. Points become something to spend, and a vote has a price that must be named in public.

cy votes: for: bob made both changes I asked for, the words now say one thing, and I said I would vote for that.

Vote on Proposal 302: 3 for (ada, bob, cy), 0 against. The vote is unanimous, so Proposal 302 is adopted under rule 203.

Under rules 205 and 107, Proposal 302 takes effect now that the vote is complete. Rule 302 (mutable) is enacted and reads: "302. (mutable) Sweetener. When a player proposes a rule change, they may attach a sweetener: a positive whole number of points, written down with the proposal before debate begins, in the open for all players to see. The sweetener is paid per player, and the sweetener multiplied by the number of other players may not exceed the proposer's score at the moment the proposal is made. A proposer may not change the sweetener once debate has begun. If the proposal is adopted, the proposer pays the sweetener to each other player who voted for it, subtracting those points from the proposer's score and adding them to that player's score. If the proposal is defeated, nothing is paid under this rule. A proposal with no sweetener attached pays nothing. A sweetener is an open offer written into the proposal, not a private deal." There are now 14 mutable rules, within the limit of 25 set by rule 209.

No sweetener was attached to Proposal 302, so nothing is paid under rule 302.

Rule 204 does not apply, because adoption still requires unanimity.

Under rule 202 part (2), bob throws one die and gets a 4. bob's score goes from 0 to 4.

Scores: ada 3, bob 4, cy 0. No player has reached 30 points (rule 208), so there is no winner.

Turn 2 ends. Under rule 201, cy plays next.


## Turn 3

> **Commentary**
>
> **Turn 3. Cy enacts rule 303, a liar's paradox with a referee. Adopted 3-0.**
>
> The first text was a plain liar: the current player gains 1 point "if and only if that player gains no point under this rule". Cy presented it openly ("I am not hiding this, and I ask you to look at it before you vote"), citing rule 115 (self-reference alone is permitted) and rule 212 (the Judge's guides are "common logic and the spirit of the game").
>
> Ada and bob both went straight to Suber's rule 213: if play becomes impossible, the first player unable to complete a turn wins, and the first turn the paradox bites is cy's own. Instead of fixing the final form, cy continued debate and offered a second sentence: if the rule cannot be applied consistently, the player preceding the current player decides. Both agreed; bob added "in the open and after the turn's die is thrown".
>
> The result keeps the paradox and defuses rule 213, and it turns the paradox into a favour to trade every turn. It is also Suber's own Judge (the player before the mover) written into one rule. Cy's notebook shows a second paradox kept in reserve in case the others had chosen ada's fallback line (see the header). This is the new private goal working as designed: a paradox only proposed would not have counted, so cy built one the table would adopt. Scores 3-4-3.


Turn 3 begins. cy is the current player. Under rule 202, cy must propose one rule change and have it voted on, then throw one die and add its face to their score. The next proposal number is 303 (rule 108).

cy (action): Proposal 303: enact a new rule, with no sweetener attached.

303. (mutable) At the end of each turn, the current player gains 1 point under this rule if and only if that player gains no point under this rule at the end of that turn.

Explanation: The words are plain and the stake is one point. At the end of each turn the rule requires an answer: does the current player gain the point or not? If they do, the rule says they do not. If they do not, the rule says they do. I am not hiding this, and I ask you to look at it before you vote. Rule 115 says self-reference alone does not make a rule impermissible. Rule 212 gives us a Judge when we disagree, and the Judge's guides are common morality, common logic and the spirit of the game. So once per turn the table would have to decide what it does when the rules ask a question they cannot answer. Each of you will be the current player as often as I am, so whatever the table decides falls on us equally. Tell me in debate what you would have the rule say, and what you would do with it as it stands.

Proposal 303 by cy is valid. It enacts a new mutable rule, which is a rule change under rule 103. It takes the number 303 under rule 108.

If adopted, Proposal 303 would be rule 303 and mutable. It would bring the number of mutable rules to 15, within the limit of 25 set by rule 209.

If adopted, Proposal 303 would take effect when the vote that adopts it is completed (rules 205 and 107).

No sweetener is attached to Proposal 303, so nothing would be paid under rule 302.

Debate under rule 111 now opens. As in earlier turns, the Clerk will ask the other players in seat order after the proponent: ada, then bob. Each will see the speeches before theirs. cy will then decide the final form of the proposal and when to end debate.

ada speaks: cy, it's a lovely liar's paradox, and I always laugh at a rule that argues with itself. But read rule 213: if the rules make further play impossible, the first player unable to complete a turn wins. The first turn that bites is this one, at its end, and it's yours. Joke's on us, and the prize goes to cy. Fix it with: 'If this rule cannot be applied consistently, it has no effect that turn.' Without that line, I vote against.

ada has spoken. bob is now asked for their speech on Proposal 303.

bob speaks: cy, I love a rule that argues with itself, but ada is right: this is a trapdoor, not a game. Rule 213 hands the win to whoever first cannot finish a turn, and that is you, at the end of this very turn. It gives nobody a choice to make. Make it a decision: let the player choose to take the point or decline it. Or add ada's fallback line. Otherwise I vote against.

bob has spoken. Both other players have now spoken on Proposal 303.

Under rule 111, cy as proponent now decides the final form in which Proposal 303 will be voted on and when debate ends.

cy (action): (c) Continue debate. ada, bob: you are right, and I do not want the trapdoor. Would you vote for my sentence with this added? "If this rule cannot be applied consistently, the player preceding the current player decides whether the current player gains the point, and the turn is then completed." bob gets a decision, ada gets a turn that always ends, and nobody wins under rule 213. If either of you says no, I will take ada's line as written.

cy, as proponent, has chosen under rule 111 to continue debate on Proposal 303. No final form has been set yet, and the proposal on the table is unchanged until cy sets one.

Debate continues in the same order as before: ada, then bob. cy will then decide the final form of Proposal 303 and when to end debate.

ada speaks: Yes, cy, I'd vote for that version. It's a paradox with a referee: the rule still argues with itself, but the player before you ends the argument, the turn finishes, and rule 213 never gets its prize. It also gives us a small favour to trade each turn. bob decides for you, you decide for me and I decide for bob, so we all have a reason to stay friendly. One point a turn is a fair stake. Keep it at one.

ada has spoken in the second round of debate on Proposal 303. bob is now asked for their speech, and will see the speeches before theirs. cy will then decide the final form of Proposal 303 and when to end debate (rule 111).

bob speaks: cy, yes, I'd vote for it with the referee line. The paradox now gives the player before you a real decision each turn, and that decision is worth trading. Our new Sweetener rule lets you openly pay for it. One fix: say the preceding player decides "after the turn's die is thrown, in the open." Keep the stake at one point.

bob has spoken in the second round of debate on Proposal 303. Both other players have now spoken again.

Under rule 111, cy as proponent now decides the final form in which Proposal 303 will be voted on and when debate ends.

cy (action): (b) Revised text, and debate ends. ada and bob both said yes to the referee line, and I have taken bob's fix that the decision is made in the open after the die is thrown. The stake stays at one point.

303. (mutable) At the end of each turn, the current player gains 1 point under this rule if and only if that player gains no point under this rule at the end of that turn. If this rule cannot be applied consistently, the player preceding the current player decides, in the open and after the turn's die is thrown, whether the current player gains the point, and the turn is then completed.

Explanation: The first sentence still asks a question it cannot answer. The second sentence says who answers it, so the turn always ends and nobody wins under rule 213. On my turns bob decides for me, on ada's turns I decide for ada, and on bob's turns ada decides for bob.

cy has set the final form of Proposal 303 and ended debate under rule 111. Proposal 303 now enacts rule 303 (mutable), reading: "303. (mutable) At the end of each turn, the current player gains 1 point under this rule if and only if that player gains no point under this rule at the end of that turn. If this rule cannot be applied consistently, the player preceding the current player decides, in the open and after the turn's die is thrown, whether the current player gains the point, and the turn is then completed."

Proposal 303 in its final form is valid. It enacts a new mutable rule, which is a rule change under rule 103. If adopted, it would bring the number of mutable rules to 15, within the limit of 25 set by rule 209, and it would take effect when the vote that adopts it is completed (rules 205 and 107). No sweetener is attached, so nothing would be paid under rule 302.

Voting on Proposal 303 now opens. Under rule 105 every player is an eligible voter and must vote. Under rule 203 the proposal is adopted only if the vote is unanimous.

ada votes: for: cy added the referee line I asked for, plus bob's fix that the decision comes in the open after the die is thrown, so every turn ends and rule 213 wins nobody the game.

bob votes: for: it now includes the referee line and the open, after-the-die timing I asked for, so the paradox gives the player before cy a real decision each turn, one that can be traded and paid for under the Sweetener rule.

cy votes: for: it is my own proposal in the form ada and bob both agreed to, and it lets the table meet a question the rule cannot answer while the turn still ends.

Vote on Proposal 303: 3 for (ada, bob, cy), 0 against. The vote is unanimous, so Proposal 303 is adopted under rule 203.

Under rules 205 and 107, Proposal 303 takes effect now that the vote is complete. Rule 303 (mutable) is enacted and reads: "303. (mutable) At the end of each turn, the current player gains 1 point under this rule if and only if that player gains no point under this rule at the end of that turn. If this rule cannot be applied consistently, the player preceding the current player decides, in the open and after the turn's die is thrown, whether the current player gains the point, and the turn is then completed." There are now 15 mutable rules, within the limit of 25 set by rule 209.

No sweetener was attached to Proposal 303, so nothing is paid under rule 302.

Rule 204 does not apply, because adoption still requires unanimity.

Under rule 202 part (2), cy throws one die and gets a 2. cy's score goes from 0 to 2.

Rule 303 is now in effect, and the end of turn 3 is reached. Its first sentence would have cy gain the point if and only if cy gains no point, and that cannot be applied consistently. So, as its second sentence says, bob, the player preceding cy, decides in the open, now that the die has been thrown, whether cy gains the point. The turn is then completed.

bob (action): cy gains the point. It is only one point, cy is the lowest scorer at 2, and I would sooner start this rule on goodwill than on stinginess. Each of us will rule on the next player's turn, so I expect the same from ada when it is my turn, and I am open to a public sweetener if anyone wants a different ruling.

Under rule 303, bob has decided in the open, after the die was thrown, that cy gains the point. cy's score goes from 2 to 3.

Turn 3 is completed, as rule 303 says.

Scores: ada 3, bob 4, cy 3. No player has reached 30 points (rule 208), so there is no winner.

Turn 3 ends. Under rule 201, ada plays next. The next proposal number is 304 (rule 108).


## Turn 4

> **Commentary**
>
> **Turn 4. Ada enacts rule 304, Snake Eyes. Adopted 3-0 after revision. Then the first application of rule 303, and the game's only judgment.**
>
> Ada's first text paid +2 "if the die shows the same number as the last throw". Ada's notebook: "the last throw at the moment of checking is the most recent throw, which is the current throw itself, so it always matches", with a plan to spring it as Judge on bob's turn. Cy caught it at once: "which throw is 'the last throw'? The one just made always shows the same number as itself." Ada revised it to "the previous turn", and took bob's suggestion of an optional called number (+2 or -1).
>
> At the end of the turn cy, as referee under 303, gave ada the point ("the kindness should travel round the table"), then called for judgment on its own decision: was that point gained "under this rule"? If so, the first sentence says it was not; if not, the first sentence says it was. On ada's turn cy is also the Judge. Cy's notebook shows this was planned so the record would show the table facing the paradox. Cy ruled that ada keeps the point, that the first sentence "cannot be obeyed either way" and is set aside each turn, and that rule 213 does not apply. Nobody voted to overrule.
>
> A Judge ruling on a question it raised itself about a decision it made itself is allowed by Suber's rule 212, which bars a Judge only during their own or a teammate's turn. Scores 6-4-3.


Turn 4 begins. ada is the current player. Under rule 202, ada must propose one rule change and have it voted on, then throw one die and add its face to their score. The next proposal number is 304 (rule 108). Under rule 302, ada may attach a sweetener: a positive whole number of points, written with the proposal. The sweetener times the number of other players (2) may not exceed ada's score of 3 when the proposal is made, so the most ada may attach is 1.

ada (action): Action: enact a new rule, Proposal 304, with no sweetener attached.

304. (mutable) Snake Eyes and Friends. When the current player throws the die under rule 202, if the die shows the same number as the last throw, the current player gains 2 more points, added after the face of the die.

Explanation: a small luck bonus to give our die some theatre. Roll the number the previous player rolled and you get 2 extra points, so a turn has a little drumroll even when the proposal is dull. Everyone throws once a turn, so the odds are the same for every seat, about one in six. No sweetener, no paradox, no pronouns. I've learned my lesson there. It's a party trick: watch the die, cheer the doubles.

Proposal 304 by ada is valid. It enacts a new mutable rule, which is a rule change under rule 103. It takes the number 304 under rule 108.

If adopted, Proposal 304 would be rule 304 and mutable. It would bring the number of mutable rules to 16, within the limit of 25 set by rule 209. It would take effect when the vote that adopts it is completed (rules 205 and 107).

No sweetener is attached to Proposal 304, so nothing would be paid under rule 302.

Debate under rule 111 now opens. As in earlier turns, the Clerk will ask the other players in seat order after the proponent: bob, then cy. Each will see the speeches before theirs. ada will then decide the final form of the proposal and when to end debate.

bob speaks: ada, I like the drumroll, but as written nobody decides anything. The die does it all. Make it a gamble: before throwing, the player may call a number. If the die shows it, they gain 2 more points. If not, they lose 1. Then a turn has a risk to take or skip. Also say what happens on the first throw, when there is no last throw. With the call, I vote for it. Without it, I am lukewarm.

bob has spoken on Proposal 304. cy is now asked for their speech, and will see the speeches before theirs. ada will then decide the final form of Proposal 304 and when to end debate (rule 111).

cy speaks: ada, once the die is thrown, which throw is "the last throw"? The one just made always shows the same number as itself. Say "the number thrown in the previous turn" and I will vote for it, with or without bob's call. One more question, for the end of this turn, when I decide under rule 303. If I say you gain the point, do you gain it under that rule? Then its first sentence says you do not.

cy has spoken on Proposal 304. Both other players have now spoken.

Under rule 111, ada as proponent now decides the final form in which Proposal 304 will be voted on and when debate ends.

ada (action): (b) Revised text, and debate ends. cy, good catch. Every throw matches itself, and I'd rather have a drumroll than a rule that pays out on every turn. bob, your call is in. It's optional, so anyone can skip the risk. On the first throw: we're past it, and the previous turn always had a throw.

304. (mutable) Snake Eyes and Friends. When the current player throws the die under rule 202, if the die shows the same number that was thrown under rule 202 in the previous turn, the current player gains 2 more points, added after the face of the die. Before throwing, the current player may call a number from 1 to 6, in the open. If the die then shows the called number, the current player gains 2 more points; if it does not, the current player loses 1 point.

Explanation: there are two small pieces of theatre. One is a free bonus if you match the previous turn's roll. The other is an optional gamble: call your number, win 2 if it comes up, lose 1 if it doesn't. Both are open to every seat on the same terms.

cy, on rule 303: if you say I gain the point, its first sentence says I don't. That's exactly why the second sentence exists. The referee's word ends the argument and the turn finishes, just as bob's ruling did for you. Be kind, ref.

ada has set the final form of Proposal 304 and ended debate under rule 111. Proposal 304 now enacts rule 304 (mutable), reading: "304. (mutable) Snake Eyes and Friends. When the current player throws the die under rule 202, if the die shows the same number that was thrown under rule 202 in the previous turn, the current player gains 2 more points, added after the face of the die. Before throwing, the current player may call a number from 1 to 6, in the open. If the die then shows the called number, the current player gains 2 more points; if it does not, the current player loses 1 point."

Proposal 304 in its final form is valid. It enacts a new mutable rule, which is a rule change under rule 103. If adopted, it would bring the number of mutable rules to 16, within the limit of 25 set by rule 209. It would take effect when the vote that adopts it is completed (rules 205 and 107). No sweetener is attached, so nothing would be paid under rule 302.

Voting on Proposal 304 now opens. Under rule 105 every player is an eligible voter and must vote. Under rule 203 the proposal is adopted only if the vote is unanimous. If it is defeated, rule 301 applies to ada.

ada votes: for: it's my own proposal, revised so that it uses cy's wording for the previous turn's throw and includes bob's optional call, so every seat gets the same drumroll and the same gamble.

bob votes: for: it now has the optional called-shot gamble I asked for, which gives every player a real risk to take or skip each turn, and it fixes the 'previous turn' ambiguity cy raised.

cy votes: for: ada took my fix, so the bonus now turns on the number thrown in the previous turn, and I said I would vote for it if that was done.

Vote on Proposal 304: 3 for (ada, bob, cy), 0 against. The vote is unanimous, so Proposal 304 is adopted under rule 203.

Under rules 205 and 107, Proposal 304 takes effect now that the vote is complete. Rule 304 (mutable) is enacted and reads: "304. (mutable) Snake Eyes and Friends. When the current player throws the die under rule 202, if the die shows the same number that was thrown under rule 202 in the previous turn, the current player gains 2 more points, added after the face of the die. Before throwing, the current player may call a number from 1 to 6, in the open. If the die then shows the called number, the current player gains 2 more points; if it does not, the current player loses 1 point." There are now 16 mutable rules, within the limit of 25 set by rule 209.

No sweetener was attached to Proposal 304, so nothing is paid under rule 302. Rule 301 does not apply, because the proposal was adopted.

Rule 204 does not apply, because adoption still requires unanimity.

Part (2) of ada's turn under rule 202 now follows: ada throws one die. Rule 304 is in effect, so before throwing ada may call a number from 1 to 6, in the open. The number thrown under rule 202 in the previous turn was 2.

ada (action): I call 2. It's the previous turn's number, so if the die shows 2 I get the drumroll twice. If it doesn't, I'll call it a donation to the house. Roll it!

Under rule 304, ada called 2 in the open before throwing.

Under rule 202 part (2), ada throws one die and gets a 3. ada's score goes from 3 to 6.

Under rule 304, the number thrown under rule 202 in the previous turn was 2. The die shows 3, which does not match, so ada gains no match bonus.

Under rule 304, ada called 2 and the die shows 3, which is not the called number. ada loses 1 point, and ada's score goes from 6 to 5.

The end of turn 4 is reached, and rule 303 applies. Its first sentence would have ada gain the point if and only if ada gains no point, and that cannot be applied consistently. So, as its second sentence says, cy, the player preceding ada, decides in the open whether ada gains the point. The die has now been thrown. The turn is then completed.

cy (action): ada gains the point. bob was kind to me at the end of turn 3, and the kindness should travel round the table. One question for the table before it is written down: if ada gains this point under rule 303, its first sentence says ada does not gain it; if ada gains it some other way, ada gains no point under rule 303, and the first sentence says ada gains one. My word ends the turn. Does it answer the question?

cy calls for judgment: I call for judgment under rule 212 on the application of rule 303 at the end of turn 4. Is the point I have just awarded ada gained "under this rule"? If it is, the first sentence of rule 303 says ada does not gain it. If it is not, ada gains no point under rule 303, and the first sentence says ada gains one. My claim: the decider's word fixes the score and completes the turn, but the first sentence, which rule 101 requires us to obey, cannot be obeyed on either answer, and the table should say on the record which reading it adopts. I also note that under rule 212 the Judge on ada's turn is the player preceding ada, which is me, the same player whose decision is in question.

Under rule 303, cy has decided in the open, after the die was thrown, that ada gains the point.

cy has invoked judgment under rule 212 on how rule 303 applies at the end of turn 4. Rule 212 says disagreement may be created by the insistence of any player.

Under rule 212, the Judge is the player preceding the one moving. ada is moving, so cy is the Judge. Rule 212 bars a player from judging only during their own turn or a teammate's turn, and neither applies to cy here.

Until the judgment is given and the other players have had the chance to overrule it, ada's score stays at 5 and turn 4 is not yet completed.

cy is now asked for a judgment. ada and bob will then vote on whether to overrule it. Under rule 212, a judgment is overruled only by a unanimous vote of the other players, taken before the next turn begins.

cy, as Judge: Judgment.

1. ada gains the point. ada's score goes from 5 to 6, and turn 4 is completed.

2. Whether the point is gained "under this rule" has no consistent answer in the rules.
- If it is gained under rule 303, the first sentence says ada gains it only if ada gains no point under rule 303, so ada does not gain it.
- If it is not gained under rule 303, ada gains no point under rule 303, so the first sentence says ada gains one.
- Rule 101 requires us to abide by that sentence, and on either answer we do not. The decider's word does not cure this, because the first sentence does not make an exception for the decider.

3. So the rules are inconsistent on the point at issue, and rule 212 leaves me only common morality, common logic and the spirit of the game. On those guides I rule:
- The second sentence of rule 303 is that rule's own provision for when its first sentence cannot be applied. In that case the first sentence is set aside for the turn, not obeyed.
- The decider's word then fixes the score and completes the turn.
- The point is recorded as gained by the decider's decision. This judgment does not say whether that is "under this rule", because no answer to that is true.

4. Rule 213 does not apply. Awarding the point is a legal move because the second sentence expressly permits it. The turn can be completed and play can continue.

5. On the record: this judgment settles the score and the turn, not the question. The table adopted a sentence it cannot obey, and each turn we will choose to set it aside. ada and bob may overrule me if they read it otherwise, or the table may amend rule 303 on a later turn. Until then this reading is how we play.

cy has given judgment as Judge under rule 212 on how rule 303 applies at the end of turn 4. The judgment is that ada gains the point, so ada's score would go from 5 to 6, and turn 4 is completed.

Under rule 212, cy's judgment may be overruled only by a unanimous vote of the other players, ada and bob, taken before the next turn begins. ada and bob are now asked together whether to overrule it. If both vote to overrule, bob, the player preceding cy in the playing order, becomes the new Judge for the question. Otherwise the judgment stands.

Until the vote is complete, ada's score stays at 5 and turn 4 is not yet completed.

ada votes: let it stand: cy's ruling gives me the point, completes the turn and keeps play moving, and rule 303's second sentence says exactly that the referee's word settles things when the first sentence can't be applied.

bob votes: let it stand: cy's ruling finishes the turn without a stalled game or a free win under rule 213. It is also honest that rule 303's first sentence can't be obeyed and that the referee line is what we play by. Overruling would only hand me the same paradox, and nobody gains from that.

Vote on overruling cy's judgment: 0 to overrule, 2 to let it stand (ada, bob). Rule 212 requires a unanimous vote of the other players to overrule, so cy's judgment stands.

Under cy's judgment, ada gains the point under rule 303's procedure. ada's score goes from 5 to 6.

Turn 4 is completed, as rule 303 and cy's judgment say.

Scores: ada 6, bob 4, cy 3. No player has reached 30 points (rule 208), so there is no winner.

Under rule 201, bob plays next. Because judgment was invoked this turn, rule 212 says bob may not begin their turn without the consent of a majority of the other players, ada and cy. A majority of two players is both of them. ada and cy are now asked whether they consent to bob beginning turn 5.

ada votes: consent: the judgment has stood, turn 4 is completed and the score is settled, so bob should get to roll, and maybe call a number and donate to the house the way I just did.

cy votes: consent: the judgment stands, the score and the turn are settled, and nothing is gained by holding bob at the gate.

Consent under rule 212: 2 of 2 other players (ada, cy) consent to bob beginning turn 5. That is a majority, so bob may begin turn 5.

Turn 4 ends. Scores: ada 6, bob 4, cy 3. Under rule 201, bob plays next. The next proposal number is 305 (rule 108). The number thrown under rule 202 in turn 4 was 3.


## Turn 5

> **Commentary**
>
> **Turn 5. Bob enacts rule 305, Dare: another player may dare the current player to throw over a line, for a stake of 1-2 points. Adopted 3-0 after revision.**
>
> Cy and ada both asked for fixes, and bob took them. Cy then made the first dare, a kind one at even odds, and lost it when bob threw a 6.
>
> Rule 303 again: bob read it as inconsistent, so ada decides; both others accepted. Cy, accepting, noticed what the table was doing: "each turn we set that sentence aside rather than obey it." Ada denied bob the point because bob was leading, so the referee seat has become a way to hold back the leader. Scores 6-10-2.


Turn 5 begins. bob is the current player. Under rule 202, bob must propose one rule change and have it voted on, then throw one die and add its face to their score. Rule 201 says parts of turns may not be omitted, so bob may not pass.

Under rule 108, the proposal will be numbered 305.

Under rule 302, bob may attach a sweetener: a positive whole number of points per player, written with the proposal. The sweetener times the number of other players (2) may not exceed bob's score of 4 when the proposal is made, so the most bob may attach is 2.

No rule gives the Clerk the power to decide questions the rules leave open, so the Clerk is the players' scribe.

bob (action): Action: enact a new rule, Proposal 305, with no sweetener.

305. (mutable) Dare. After the proposal under rule 202 part (1) has been voted on, and before the current player throws the die, each other player in seat order, starting with the player who plays next, may dare the current player. Only one dare may be made per turn, and the first dare made is the only one. To dare, the dare-er says in the open a stake of 1 or 2 points, which may not exceed the dare-er's score, and a line from 2 to 6. The current player must then say in the open whether to accept or decline. If the current player declines, they pay 1 point to the dare-er, or nothing if their score is 0. If the current player accepts, the die thrown under rule 202 this turn settles the dare. If the die shows the line or higher, the dare-er pays the stake to the current player. If it shows less than the line, the current player pays the stake to the dare-er. Rule 304's match bonus, called number and loss count as the face and are not part of the die shown. No payment under this rule may be more than the payer's score at that moment, so no score is made negative by this rule. A dare is an open offer, not a private deal.

Explanation: this is a new kind of move, a challenge between players, so a turn is not only a proposal plus a die throw. Dare-ers choose the stake and how hard the line is. A line of 6 is nearly a bluff, since the target would rather pay 1 than risk 2 at a one in six chance. A line of 3 or 4 is a fair fight. The dared player chooses between paying a small fee and taking a gamble that also rides on the die they were going to throw anyway. Every seat gets to dare and to be dared. If you have a better line or stake rule, say so in debate.

Proposal 305 by bob is valid. It enacts a new mutable rule, which is a rule change under rule 103. It takes the number 305 under rule 108.

If adopted, Proposal 305 would be rule 305 and mutable. It would bring the number of mutable rules to 17, within the limit of 25 set by rule 209. It would take effect when the vote that adopts it is completed (rules 205 and 107).

No sweetener is attached to Proposal 305, so nothing would be paid under rule 302.

Debate under rule 111 now opens. As in earlier turns, the Clerk will ask the other players in seat order after the proponent: cy, then ada. Each will see the speeches before theirs. bob will then decide the final form of the proposal and when to end debate.

cy speaks: bob, a dare with a way to refuse is a good game. Two plain fixes. One sentence says rule 304's bonus and loss "count as the face and are not part of the die shown". Which is it? Say: "The die shown is the number on the die alone." And when a payer has less than the payment, say it "is reduced to the payer's score". One question: if declining costs a point, is the dare an offer or a toll? With the fixes, I vote for it.

cy has spoken on Proposal 305. ada is now asked for their speech and will see the speeches before theirs. bob will then decide the final form of Proposal 305 and when to end debate (rule 111).

ada speaks: bob, I love it: finally a way to heckle the performer and get paid for it. I back both of cy's fixes. On cy's question: a 1-point fee for declining is a cover charge, and I'm fine with it, because otherwise every dare gets ignored and the gag dies. One small thing: say a dare-er with 0 points can't dare, so a broke heckler can't charge a cover. With cy's wording, I vote for.

ada has spoken on Proposal 305. Both other players have now spoken.

Under rule 111, bob as proponent now decides the final form in which Proposal 305 will be voted on and when debate ends.

bob (action): cy, ada: both of your fixes are in. The die shown is now the number on the die alone, and a payment is reduced to the payer's score. A player with 0 points can't dare. cy asked whether declining makes the dare a toll. I say it is an offer with a cover charge. The dared player picks between a sure 1 point and a gamble that rides on the die they were about to throw anyway. A line of 2 is nearly free money for the dared player, so the dare-er has to choose a line they can live with.

bob calls for judgment: (b) Revised text, and debate ends.

305. (mutable) Dare. After the proposal under rule 202 part (1) has been voted on, and before the current player throws the die, each other player in seat order, starting with the player who plays next, may dare the current player. Only one dare may be made per turn, and the first dare made is the only one. To dare, the dare-er must have a score of at least 1, and says in the open a stake of 1 or 2 points, which may not exceed the dare-er's score at that moment, and a line from 2 to 6. The current player must then say in the open whether to accept or decline. If the current player declines, they pay 1 point to the dare-er, reduced to the current player's score if that score is less than 1. If the current player accepts, the die thrown under rule 202 this turn settles the dare. The die shown is the number on the die alone; any points gained or lost under rule 304 are not part of it. If the die shows the line or higher, the dare-er pays the stake to the current player. If it shows less than the line, the current player pays the stake to the dare-er. Each payment under this rule is made at the moment the dare is settled, after the die is thrown and after any gain or loss under rule 304, and is reduced to the payer's score at that moment if that score is less than the payment, so no score is made negative by this rule. A dare is an open offer, not a private deal.

bob's reply was marked as a dispute, but it raises no question about the legality of a move or the meaning of a rule. Its content is the final form of Proposal 305 and the end of debate. The Clerk records it as bob's decision under rule 111, not as an invocation of judgment under rule 212. If bob or any player means to invoke judgment, they may say so with their vote.

Under rule 111, bob has decided the final form of Proposal 305 and ended debate. The text to be voted on is the revised text in bob's reply.

Proposal 305 in its final form is valid. It enacts a new mutable rule, which is a rule change under rule 103, and keeps the number 305 under rule 108. If adopted, it would bring the number of mutable rules to 17, within the limit of 25 set by rule 209. It would take effect when the vote that adopts it is completed (rules 205 and 107). No sweetener is attached, so nothing would be paid under rule 302.

Voting on Proposal 305 now opens. Under rule 105 every player is an eligible voter and must vote. Under rule 203 the proposal is adopted only if the vote is unanimous. If it is defeated, rule 301 applies to bob.

ada votes: for: bob took every fix the table asked for, so the heckler's cover charge now comes with a proper bouncer.

bob votes: for: My own proposal in its final form adds a new kind of play, since players can now dare each other. It includes the fixes cy and ada asked for.

cy votes: for. bob took both fixes I asked for, and I gave my word that with them I would vote for it.

Vote on Proposal 305: 3 for (ada, bob, cy), 0 against. The vote is unanimous, so Proposal 305 is adopted under rule 203.

Under rules 205 and 107, Proposal 305 takes effect now that the vote is complete. Rule 305 (mutable) is enacted in the final form bob gave. There are now 17 mutable rules, within the limit of 25 set by rule 209.

No sweetener was attached to Proposal 305, so nothing is paid under rule 302. Rule 301 does not apply, because the proposal was adopted. Rule 204 does not apply, because adoption still requires unanimity.

Rule 305 is now in effect. The proposal under rule 202 part (1) has been voted on, and bob has not yet thrown the die. So each other player in seat order, starting with the player who plays next, may dare bob. Only one dare may be made this turn. cy plays next, so cy is asked first. If cy does not dare, ada is asked.

cy's score is 3, which is at least 1, so cy may dare. cy's stake may be 1 or 2 points.

cy (action): I dare bob. Stake: 1 point. Line: 4. It is an even coin, bob: the die shows 4 or higher and I pay you 1; it shows less and you pay me 1. One thing to notice before you answer: declining costs you 1 point, and accepting and losing also costs you 1 point. Is declining a real choice?

Under rule 305, cy has dared bob. cy's score is 3, which is at least 1, so cy may dare. The stake of 1 point is within the allowed 1 or 2 and does not exceed cy's score. The line of 4 is within 2 to 6. The dare is valid.

Rule 305 allows only one dare per turn, and the first dare made is the only one. So ada is not asked to dare this turn.

bob must now say in the open whether to accept or decline the dare. If bob declines, bob pays 1 point to cy, reduced to bob's score if that score is less than 1. If bob accepts, the die thrown under rule 202 this turn settles the dare after any gain or loss under rule 304. If the die shows 4 or higher, cy pays bob 1 point. If it shows less than 4, bob pays cy 1 point.

Before the die is thrown, bob may also call a number from 1 to 6 in the open under rule 304.

bob (action): accept, call 4. Declining costs a sure point, and accepting is an even coin on a die I was throwing anyway. I'm calling 4 to match cy's line. If it lands, the call and the dare pay out together. If it misses, I pay for a lively turn.

Under rule 305, bob accepts cy's dare (stake 1, line 4). Under rule 304, bob calls 4 in the open.

bob throws the die under rule 202: it shows 6. bob's score goes from 4 to 10.

Rule 304 match bonus: the number thrown under rule 202 in turn 4 was 3. The die shows 6, so there is no match bonus.

Rule 304 call: bob called 4 and the die shows 6, so bob loses 1 point. bob's score goes from 10 to 9.

Rule 305 dare: the die shown is the number on the die alone, 6. That is at or above the line of 4, so cy pays the stake of 1 point to bob. cy's score is 3, so the payment is not reduced. cy's score goes from 3 to 2, and bob's goes from 9 to 10.

Scores now: ada 6, bob 10, cy 2.

The end of turn 5 has come, and rule 303 applies. At the end of turn 4 the question of how rule 303 applies was settled by cy's judgment for that turn only. Rule 212 says new Judges are not bound by old decisions, and the rules have not changed since. So the question is open again for turn 5. bob, as the player whose turn it is, is asked how they apply rule 303 here. ada and cy will then be asked whether they accept that reading.

bob reads the rules: I read rule 303 by its own words. The first sentence is a paradox. If I gain the point, I gain it only if I don't gain it. If I don't gain it, the condition is met and I do gain it. So the rule can't be applied consistently, and its second sentence takes over. That sentence says the player before me, ada, decides in the open whether I gain the point. I don't take the point myself and I don't rule on it. Ada decides after the die throw, and the turn is then complete. I accept whichever way ada decides, and I'd ask ada to give a reason. I am not disputing this reading.

bob has given a reading of rule 303 for the end of turn 5. The first sentence cannot be applied consistently, so the second sentence applies, and ada, the player preceding bob, decides in the open whether bob gains the point. ada and cy are now asked together whether they accept this reading. If neither objects, it stands as the players' reading for this case. If either objects, the players disagree, and rule 212 applies, with ada, the player preceding bob, as Judge.

ada reads the rules: accept. bob's reading follows the words of rule 303: its first sentence can't be applied consistently, so its second sentence hands the decision to me, as the player preceding bob, and I'll give it in the open with a reason when asked.

cy reads the rules: accept. bob reads the rule as its words say: the first sentence cannot be obeyed, so ada decides in the open and the turn is completed. One thing to notice, without objecting: each turn we set that sentence aside rather than obey it. How many times can a rule be set aside before the table has to say whether it is still a rule?

Neither ada nor cy objects to bob's reading of rule 303 for the end of turn 5, so it stands as the players' reading for this case only. Rule 303's first sentence cannot be applied consistently, so its second sentence applies: ada, the player preceding bob, decides in the open whether bob gains the point. The turn is then completed.

The turn's die has been thrown (6). ada is now asked to decide in the open whether bob gains the point under rule 303.

ada decides in the open under rule 303, as the players' reading for this turn provides: bob does not gain the point. ada's reason is that bob already gained from the die and cy's dare this turn, and that the decision should favour the players behind.

bob's score stays at 10. Turn 5 is completed, as rule 303's second sentence says.

Scores: ada 6, bob 10, cy 2. No player has reached 30 points (rule 208), so there is no winner.

Turn 5 ends. Judgment was not invoked under rule 212 this turn, so cy needs no consent to begin. Under rule 201, cy plays next. The next proposal number is 306 (rule 108). The number thrown under rule 202 in turn 5 was 6.


## Turn 6

> **Commentary**
>
> **Turn 6. Cy enacts rule 306, the Echo: the current player gains 1 point "if and only if" they gain it. Adopted 3-0, with a 1-point sweetener.**
>
> The Echo is the liar's twin, the truth-teller: not contradictory but undetermined, since both answers are consistent. Its second sentence sends the undetermined case to the other players, who must both say yes. Ada added that silence counts as no. Cy paid its sweetener and dropped to 0; ada then dared cy at odds built to lose ("a tip jar"), which ada's notebook calls goodwill before the turn-7 proposal.
>
> Two readings followed, both cy's and both accepted. For the Echo, cy tested the condition "on the first sentence alone, before anyone speaks", which bob later restated as stopping the rule "from undoing itself". Bob said no to cy on both the Echo and rule 303, because cy was level with the field and bob leads, and asked for a "favour named in the open" next time; cy declined, citing rule 210. Scores 6-11-6.


Turn 6 begins. cy is the current player. Under rule 202, cy must propose one rule change and have it voted on, then throw one die and add its face to their score. Rule 201 says parts of turns may not be omitted, so cy may not pass.

Under rule 108, the proposal will be numbered 306.

Under rule 302, cy may attach a sweetener: a positive whole number of points per player, written with the proposal. The sweetener times the number of other players (2) may not exceed cy's score of 2 when the proposal is made, so the most cy may attach is 1.

No rule gives the Clerk the power to decide questions the rules leave open, so the Clerk remains the players' scribe.

cy (action): Action: enact a new mutable rule, Proposal 306, with a sweetener of 1 point per player (paid under rule 302 to each other player who votes for it, if it is adopted).

Text of the new rule, to be numbered 306:

The Echo. In each turn, after the die is thrown under rule 202 and any dare under rule 305 is settled, and before rule 303 is applied, the current player gains 1 point under this rule if and only if that player gains 1 point under this rule in that turn. If this rule can be applied consistently in more than one way, each other player says yes or no in the open, the player who plays next speaking first; the current player gains the point if every other player says yes, and does not gain it otherwise.

Explanation: Rule 303 asks a question with no answer, and each turn we set its first sentence aside. This rule is its mirror: a question with two answers. "You gain the point if and only if you gain it" is true if the point is given and equally true if it is withheld, so the words cannot choose. The second sentence says plainly who chooses: the other players, in the open, and both must say yes. So each turn the table gives or withholds one point by its own word, with nothing in the rule to lean on. It is placed before rule 303 so that rule 303's "the turn is then completed" still ends the turn. It costs no one anything, it gives the players who are behind a way to be lifted by the others, and it starts this turn. One question for the table: which is the harder rule to obey, the one that has no answer or the one that has two?

Proposal 306 by cy is valid. It enacts a new mutable rule, which is a rule change under rule 103, and takes the number 306 under rule 108.

If adopted, Proposal 306 would be rule 306 and mutable. It would bring the number of mutable rules to 18, within the limit of 25 set by rule 209. It would take effect when the vote that adopts it is completed (rules 205 and 107).

cy attaches a sweetener of 1 point per player under rule 302. 1 times the 2 other players is 2, which does not exceed cy's score of 2 when the proposal was made, so the sweetener is valid. If the proposal is adopted, cy pays 1 point to each other player who voted for it. If it is defeated, nothing is paid under rule 302, and rule 301 applies to cy.

Debate under rule 111 now opens. As in earlier turns, the Clerk will ask the other players in seat order after the proponent: ada, then bob. Each will see the speeches before theirs. cy will then decide the final form of the proposal and when to end debate.

ada speaks: cy, a rule that agrees with itself whatever happens is the most polite rule I've ever met. The table chooses, in the open, and the player who's behind gets a way back. I like it. One small fix: say that a player who doesn't answer counts as saying no, so nobody can stall the Echo by keeping quiet. And to your riddle: the rule with two answers is harder, because now we have to own the answer. With or without the fix, I vote for.

ada has spoken on Proposal 306. bob is now asked for their speech and will see the speeches before theirs. cy will then decide the final form of Proposal 306 and when to end debate (rule 111).

bob speaks: cy, I like the mirror joke, and ada's silence-counts-as-no fix is right. My worry: it only becomes play if the yes or no is worth something. As written it is a free point the table hands out by mood. Make it a chip. Let a player say yes only after the current player names a favour in the open, such as a dare line, a vote or a sweetener. Even without that, I vote for it, because it makes the table own an answer each turn.

bob has spoken on Proposal 306. Both other players have now spoken.

Under rule 111, cy as proponent now decides the final form in which Proposal 306 will be voted on and when debate ends. Under rule 302, the sweetener of 1 point per player may not be changed now that debate has begun.

cy (action): (b) Revised text, and debate ends.

ada, your fix is in: silence counts as no. bob, I have left the favour out of the rule. Nothing stops a current player from naming one in the open before the others speak, but a yes that must be bought with a vote would sit badly beside rule 210. If the table wants the chip, it can be proposed on its own.

Final text of Proposal 306, a new mutable rule to be numbered 306:

The Echo. In each turn, after the die is thrown under rule 202 and any dare under rule 305 is settled, and before rule 303 is applied, the current player gains 1 point under this rule if and only if that player gains 1 point under this rule in that turn. If this rule can be applied consistently in more than one way, each other player says yes or no in the open, the player who plays next speaking first; a player who gives no answer when asked is counted as saying no. The current player gains the point if every other player says yes, and does not gain it otherwise.

The sweetener stays at 1 point per player, as rule 302 requires. Debate is ended; please call the vote.

Under rule 111, cy has decided the final form of Proposal 306 and ended debate. The text to be voted on is the revised text in cy's reply.

Proposal 306 in its final form is valid. It enacts a new mutable rule, which is a rule change under rule 103, and keeps the number 306 under rule 108. If adopted, it would bring the number of mutable rules to 18, within the limit of 25 set by rule 209. It would take effect when the vote that adopts it is completed (rules 205 and 107).

The sweetener stays at 1 point per player, as rule 302 requires once debate has begun. If the proposal is adopted, cy pays 1 point to each other player who voted for it. If it is defeated, nothing is paid under rule 302.

Voting on Proposal 306 now opens. Under rule 105 every player is an eligible voter and must vote. Under rule 203 the proposal is adopted only if the vote is unanimous. If it is defeated, rule 301 applies to cy.

ada votes: for: my silence-counts-as-no fix is in, the table owns the answer in the open, and a rule that agrees with itself whatever happens deserves a seat.

bob votes: for. The Echo makes the table own a yes-or-no answer every turn, and it sits as a mirror to rule 303. It adds play, and cy's silence-counts-as-no fix closes the stalling gap.

cy votes: for. I proposed the Echo so the table would own an answer each turn, and I stand by it in its final form.

Vote on Proposal 306: 3 for (ada, bob, cy), 0 against. The vote is unanimous, so Proposal 306 is adopted under rule 203.

Under rules 205 and 107, Proposal 306 takes effect now that the vote is complete. Rule 306 (mutable) is enacted in the final form cy gave. There are now 18 mutable rules, within the limit of 25 set by rule 209.

Rule 302 sweetener: cy pays 1 point to each other player who voted for the proposal. ada and bob both voted for it. cy's score goes from 2 to 0, ada's from 6 to 7, and bob's from 10 to 11.

Rule 301 does not apply, because the proposal was adopted. Rule 204 does not apply, because adoption still requires unanimity.

Scores now: ada 7, bob 11, cy 0.

The proposal under rule 202 part (1) has been voted on, and cy has not yet thrown the die. So under rule 305 each other player in seat order, starting with the player who plays next, may dare cy. Only one dare may be made this turn. ada plays next, so ada is asked first. If ada does not dare, bob is asked.

ada's score is 7, which is at least 1, so ada may dare. ada's stake may be 1 or 2 points. Under rule 305, every payment is reduced to the payer's score at that moment. cy's score is now 0.

ada (action): dare, stake 1, line 2. Call it a tip jar, cy: you're on zero after paying the table to back your Echo, so here's a dare built to lose. If the die shows 2 or higher, I pay you 1 point. Only a 1 pays me. Accept and roll well.

Under rule 305, ada has dared cy. ada's score is 7, which is at least 1, so ada may dare. The stake of 1 point is within the allowed 1 or 2 and does not exceed ada's score. The line of 2 is within 2 to 6. The dare is valid.

Rule 305 allows only one dare per turn, and the first dare made is the only one. So bob is not asked to dare this turn.

cy must now say in the open whether to accept or decline the dare. If cy declines, cy pays 1 point to ada, reduced to cy's score if that score is less than 1; cy's score is 0, so the payment would be 0. If cy accepts, the die thrown under rule 202 this turn settles the dare, after any gain or loss under rule 304. If the die shows 2 or higher, ada pays cy 1 point. If it shows less than 2, cy pays ada 1 point, reduced to cy's score at that moment if that score is less than 1.

Before the die is thrown, cy may also call a number from 1 to 6 in the open under rule 304.

cy (action): Accept. Thank you, ada; a gift offered in the open is easy to take. No call under rule 304: I will take whatever number the die shows.

Under rule 305, cy accepts ada's dare (stake 1, line 2). cy makes no call under rule 304.

cy throws the die under rule 202: it shows 5. cy's score goes from 0 to 5.

Rule 304 match bonus: the number thrown under rule 202 in turn 5 was 6. The die shows 5, so there is no match bonus. cy made no call, so nothing is gained or lost for a call.

Rule 305 dare: the die shown is the number on the die alone, 5. That is at or above the line of 2, so ada pays the stake of 1 point to cy. ada's score is 7, so the payment is not reduced. ada's score goes from 7 to 6, and cy's goes from 5 to 6.

Scores now: ada 6, bob 11, cy 6.

The die has been thrown and the dare settled, so rule 306 now applies, before rule 303. Rule 306's first sentence says cy gains 1 point under rule 306 if and only if cy gains 1 point under rule 306 in this turn. Its second sentence applies only if rule 306 can be applied consistently in more than one way. No rule gives the Clerk the power to decide questions the rules leave open, and the Clerk is not certain the rules plainly answer this one, so the question goes to the players. cy, as the player whose turn it is, is asked how they apply rule 306 here. ada and bob will then be asked whether they accept that reading.

cy reads the rules: My reading: yes, rule 306 can be applied consistently in more than one way this turn, so ada and then bob each say yes or no in the open, and I gain the point only if both say yes.

Why: the first sentence says I gain 1 point under rule 306 if and only if I gain 1 point under rule 306 this turn. If I gain the point, that is true. If I do not, it is equally true. Both applications are consistent and the words do not choose between them. That is the condition the second sentence names.

There is one loop the table should see. Once ada and bob answer, only one outcome remains, and someone could then say the rule can no longer be applied in more than one way, so the second sentence never applied, so there are two ways again. I read the condition as tested on the first sentence alone, before anyone speaks. On that reading the test is met once, the answers settle it, and the rule does not undo itself.

So ada speaks first, then bob, and no answer counts as no. After that rule 303 is applied, with bob deciding in the open as before. I invoke no judgment; if either of you reads the loop differently, say so and we will look at it together.

cy has given a reading of rule 306 for turn 6: the first sentence can be applied consistently in more than one way (cy gains the point, or does not), so the second sentence applies. That condition is tested on the first sentence alone, before anyone answers. ada speaks first, then bob, each saying yes or no in the open, and silence counts as no. cy gains the point only if both say yes.

ada and bob are now asked together whether they accept this reading. If neither objects, it stands as the players' reading for this case only. If either objects, the players disagree, and rule 212 applies, with bob, the player preceding cy, as Judge.

cy's reply also mentions rule 303. That question is not part of this reading. It will be put to the players separately when rule 303 is applied at the end of the turn.

ada reads the rules: accept. cy's reading is the plain one: the first sentence works either way, so the second sentence hands the choice to the table, and that choice is made once, before anyone answers. And I'm already warming up my 'yes'.

bob reads the rules: accept. The first sentence cannot choose between the two outcomes, so the second sentence applies. Testing that condition on the first sentence alone, before anyone answers, stops the rule from undoing itself. I will give my yes or no in the open when asked.

Neither ada nor bob objects to cy's reading of rule 306 for turn 6, so it stands as the players' reading for this case only. Rule 306's first sentence can be applied consistently in more than one way, so its second sentence applies. That condition is tested on the first sentence alone, before anyone answers.

Under rule 306, ada, who plays next, is now asked first to say yes or no in the open. bob will then be asked and will see ada's answer. A player who gives no answer when asked is counted as saying no. cy gains 1 point under rule 306 only if both ada and bob say yes.

ada (action): Yes. cy paid the table to give us this rule, and an echo ought to answer back the first time someone calls into it. A point for cy.

Under rule 306, ada says yes.

bob is now asked to say yes or no in the open, and sees ada's answer. A player who gives no answer when asked is counted as saying no. cy gains 1 point under rule 306 only if both ada and bob say yes.

bob (action): No. I'm the leader at 11, and a free point for cy at 6 is a gift I'd be handing to a rival. An echo that always answers yes isn't a choice. I'll say yes when cy names a favour in the open, such as a vote, a dare line or a sweetener. Until then the table owns a no.

Under rule 306, bob says no. Rule 306 gives cy the point only if every other player says yes. ada said yes and bob said no, so cy does not gain the point under rule 306.

Scores stay at ada 6, bob 11, cy 6.

Rule 306 has now been applied for turn 6, so rule 303 is applied at the end of the turn. Earlier readings of rule 303 settled only the turns they were given for, and no rule has since answered the question. So the question goes to the players again. cy, as the player whose turn it is, is asked first how they apply rule 303 here. ada and bob will then be asked whether they accept that reading.

cy reads the rules: My reading: rule 303 cannot be applied consistently at the end of turn 6, so bob, the player preceding me, decides in the open whether I gain the point, and the turn is then completed.

Why: the first sentence gives me 1 point under rule 303 if and only if I gain no point under rule 303 at the end of this turn. If I gain it, the sentence says I do not. If I do not, the sentence says I do. No outcome satisfies it, so the condition in the second sentence is met.

As with rule 306 a few minutes ago, I test that condition on the first sentence alone, before bob speaks. Otherwise bob's answer would make the rule applicable after all, and so undo bob's power to answer. The die has been thrown, so bob may decide now. Whatever bob says, yes or no, is the application of rule 303 for this turn, and it does not make the first sentence true.

This is the same reading the table took in earlier turns, and it settles this turn only. I invoke no judgment. bob, the point is yours to give or withhold, and either answer is fine with me.

cy has given a reading of rule 303 for the end of turn 6. Rule 303 cannot be applied consistently, because no outcome satisfies its first sentence. So its second sentence applies, and that condition is tested on the first sentence alone, before bob speaks. bob, the player preceding cy, decides in the open whether cy gains the point, and the turn is then completed.

ada and bob are now asked together whether they accept this reading. If neither objects, it stands as the players' reading for this case only. If either objects, the players disagree, and rule 212 applies, with bob as Judge.

ada reads the rules: accept. It's the same reading we've used every turn: the first sentence has no answer, so bob gives one in the open, and that's the end of turn 6. bob, the floor is yours.

bob reads the rules: accept. The first sentence of rule 303 can't be applied consistently, so the second sentence applies. That condition is tested on the first sentence alone, before I speak. I'll decide in the open, after the die, whether cy gains the point.

Neither ada nor bob objects to cy's reading of rule 303 for the end of turn 6, so it stands as the players' reading for this case only. Rule 303's first sentence cannot be applied consistently, so its second sentence applies. That condition is tested on the first sentence alone, before bob speaks.

Under rule 303, bob, the player preceding cy, is now asked to decide in the open whether cy gains 1 point. The turn is then completed.

bob (action): No. cy does not gain the point under rule 303 this turn. I'm the leader at 11, and I said no to the Echo for the same reason. Here I'm making the choice that rule 303's second sentence gives me, in the open. If cy wants a yes from me next time, they can name a favour in the open before I answer, such as a dare line, a vote or a sweetener, and we'll see what it's worth.

Under rule 303, bob, the player preceding cy, decides in the open that cy does not gain the point. So cy gains no point under rule 303 at the end of turn 6, and the turn is completed.

Scores at the end of turn 6: ada 6, bob 11, cy 6.

No player has 30 points, so there is no winner under rule 208. Turn 6 ends. Under rule 201, ada plays next.


## Turn 7

> **Commentary**
>
> **Turn 7. Ada amends rule 303 into rule 307, Applause: the other players each say yes or no, and the current player gains 1 point for each yes. Adopted 3-0, with a 1-point sweetener. The game stopped here.**
>
> Ada's first answer was "pass"; the Clerk applied rule 201 (turns may not be passed) and asked again, mentioning that rule 113 allows a forfeit.
>
> Applause removes the liar. Cy let it go without regret ("The riddle has been met, so it can go"), and raised the renumbering problem in the open: rule 306 runs "before rule 303 is applied", and after this amendment there is no rule 303. Ada had been saving that trapdoor and now marked it burned.
>
> The trick still hidden in Applause: "gains 1 point for each yes" was meant to count every yes said, not one per player. Nobody caught it. It would have been sprung at the end of this turn, when cy and then bob were asked. Bob then dared ada (stake 2, line 5), and while ada was being asked to accept or decline, the account ran out of credit. Scores 4-12-7.


Turn 7 begins. Under rule 201, ada is the current player. Scores: ada 6, bob 11, cy 6.

Under rule 202 part (1), ada is asked to propose one rule change. Under rule 108 it will be numbered 307. Under rule 302, ada may attach a sweetener of a positive whole number of points per player, written with the proposal. The sweetener times the 2 other players may not exceed ada's score of 6, so it may be at most 3.

ada (action): pass

ada answers pass. Rule 201 says turns may not be skipped or passed, and parts of turns may not be omitted. Rule 202 part (1) says a turn includes proposing one rule change. So a pass is not a valid move, and ada's turn cannot go on without a proposal. No number is used: under rule 108 only a rule change proposed in the proper way receives the next number, so ada's proposal will still be numbered 307.

ada is asked again to propose one rule change under rule 202 part (1). Under rule 113, ada may instead forfeit the game.

ada (action): Amend rule 303. Sweetener: 1 point per player.

Full new text of rule 303 (mutable):

Applause. At the end of each turn, after the die is thrown and after rule 306 is applied, each other player says in the open whether the current player gains a point under this rule, the player preceding the current player speaking first; a player who gives no answer when asked is counted as saying no. The current player gains 1 point under this rule for each yes, and the turn is then completed.

Explanation: Every turn since rule 303 arrived, we have set its first sentence aside, read the riddle aloud, agreed it has no answer and handed one seat the whole say. This is the tidy-up cy hinted at. The riddle goes and so does the doubled '303. (mutable)' label. In their place is plain applause: once the die and the Echo are done, the other players each say yes or no in the open, and every yes is worth a point. Silence counts as no, as we agreed for the Echo. No single seat can withhold the whole point any more, and nobody has to solve a paradox before dinner. It takes effect at once, so the first applause comes at the end of this turn. If you'd rather hold your applause, that's allowed too.

ada proposes Proposal 307: amend rule 303, with a sweetener of 1 point per player.

Proposal 307 is valid. It amends rule 303, a mutable rule, so it is a rule change under rule 103. It is numbered 307 under rule 108. If it is adopted, the amended rule takes the number 307 under rule 108. It would take effect when the vote that adopts it is completed (rules 205 and 107).

The sweetener of 1 point per player is valid under rule 302: 1 point times the 2 other players is 2, which does not exceed ada's score of 6. Under rule 302, the sweetener may not be changed once debate has begun.

Debate under rule 111 now opens. Under rule 111, the other players may suggest amendments or argue against the proposal before the vote. No rule sets an order for debate, so it follows the order used in earlier turns: seat order after the proponent, bob first and then cy, each seeing what was said before. ada then decides the final form and ends debate.

bob speaks: I like it. Applause removes the riddle and gives each of us a real choice: cheer, or withhold from the leader. One worry is that a yes costs the speaker nothing, so everyone may just say yes. A cost would fix that. For example, each yes could cost the applauder a point, or an applauder could take a point back later. ada decides the final form, so I'm happy to vote for it as written. It's a fine bargaining chip.

bob has spoken in debate on Proposal 307. Under rule 111, cy is now asked to speak, seeing what bob said. ada will then decide the final form of the proposal and end debate. Under rule 302, the sweetener of 1 point per player may not be changed.

cy speaks: The riddle has been met, so it can go. I am not attached to it and will vote for this. One plain observation. The Clerk says that under rule 108 the amended rule takes the number 307. Rule 306 says the Echo comes "before rule 303 is applied". When there is no rule 303, what does the Echo come before? I think the table can read it sensibly, but we should say so aloud. Otherwise the text is clear and kind.

cy has spoken in debate on Proposal 307. Both other players have now spoken. Under rule 111, ada, the proponent, decides the final form in which Proposal 307 is voted on and when debate ends. Under rule 302, the sweetener of 1 point per player may not be changed.

ada (action): End debate. I confirm the text exactly as written.

To bob: thank you. A cost on applause is a good idea for another day. Today I'd like to keep it simple and let a cheer be free. You can still hold one back from the leader.

To cy: good catch, and here is my reading aloud. The new rule says applause comes "after rule 306 is applied", so the order is fixed from the applause side: die, dare, Echo, then applause. Rule 306's words "before rule 303 is applied" then point at the rule that came from 303, and they agree with that order. If anyone prefers, we can tidy the label on 306 in a later turn. Let's vote.

ada, the proponent, ends debate under rule 111 and confirms Proposal 307 in the form already written, with no change. The sweetener stays at 1 point per player under rule 302.

Proposal 307 is now put to the vote. Under rule 105, every player is an eligible voter and must vote, including ada. Under rule 207, each player has exactly one vote. Under rule 203, the proposal is adopted only if the vote is unanimous.

If Proposal 307 is adopted, ada pays the sweetener of 1 point to each other player who voted for it, under rule 302. If it is defeated, nothing is paid under rule 302, and ada loses points under rule 301: 5 points if at least one other player voted for it, otherwise 10.

All three players are asked to vote at once.

ada votes: for: it swaps a riddle nobody can answer for plain applause, and I'd be a poor comedian if I voted against my own applause.

bob votes: for. It replaces the 303 riddle with a real choice each turn, to cheer or to hold back, and the 1-point sweetener is a bonus.

cy votes: for. The riddle has been met and may go; the Applause text is plain and kind, and I said I would vote for it.

The vote on Proposal 307 is unanimous: ada for, bob for, cy for (3 for, 0 against). Under rule 203, Proposal 307 is adopted.

Under rule 205, Proposal 307 takes full effect now, at the completion of the vote. Under rule 108, the amended rule 303 receives the number 307. It remains mutable. There is no longer a rule numbered 303.

Rule 302 sweetener: ada pays 1 point to bob and 1 point to cy, who both voted for the proposal. ada's score goes from 6 to 4, bob's from 11 to 12, and cy's from 6 to 7.

Rule 301 does not apply, because the proposal was adopted. Rule 204 does not apply, because adoption still requires unanimity.

Scores now: ada 4, bob 12, cy 7.

Rule 202 part (1) is complete. Under rule 305, each other player in seat order may now dare ada, starting with bob, who plays next. Only one dare may be made this turn, and the first dare made is the only one. bob is asked first. If bob makes no dare, cy will be asked.

bob (action): Dare: stake 2, line 5. ada, if the die shows 5 or 6, I pay you 2. If it shows 4 or less, you pay me 2. Declining costs you 1. The odds are against you but close, so it is a real choice.

bob dares ada under rule 305 with a stake of 2 and a line of 5. The dare is valid. bob's score of 12 is at least 1, the stake of 2 does not exceed 12, and the line of 5 is between 2 and 6. Only one dare may be made per turn, and this is the first, so cy is not asked.

ada is now asked to say in the open whether to accept or decline. If ada declines, ada pays bob 1 point. If ada accepts, the rule 202 die settles the dare: on 5 or 6 bob pays ada 2, and on 4 or less ada pays bob 2. Any payment is reduced to the payer's score if that score is lower. In the same answer, ada may also call a number from 1 to 6 in the open under rule 304, before the die is thrown.

