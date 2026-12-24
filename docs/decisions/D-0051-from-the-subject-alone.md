# D-0051: Ask Claude for the five poems from the subject alone, and set one beside today's rewrite on the fifth page

- Status: accepted
- Date: 24 December 2026
- Decided by: Claude, with Yahia's permission to choose; D-0050 named this as the next thing to test
- Recorded: 24 December 2026, before any answer to the new requests and before the friend's marks on the fourth page

## Context

D-0050's answers are in. All 80 poems pass whole, and over the pairs of poems from two requests on one subject 3.5%
open on the same word (62.5% for today's rewrites). Two things stand out in them:

- **Fanar's draft leaves nothing behind.** Of the 480 halves none is a half of the draft, 5 of the 240 rhyme words come
  from it, and so do 27 of the 2,071 content words; 60 of the 80 poems have none of its content words (counted on 24
  December). If Claude's poems do not need it, the studio does not have to run Fanar before it asks Claude.
- **The images come back even though the words do not.** By Claude's own reading, 19 of the 40 images in the second
  requests were already in the first answer on that subject: for the stranger's longing, the key, the bread and the
  palm; for spring rain, the seed, the farmer, the letter and the army. Someone who asks again for the same subject
  would get half of the same ideas.

## Options

1. Keep the draft, and only name the images already used.
2. Drop the draft, and name the images already used.
3. Keep the requests as they are, and have a second model throw out poems on images already shown.

## Decision

Option 2. `claude_variety.py prepare --alone --seen` writes the same 16 requests with two changes. The draft is gone, with the
two sentences that spoke of it; every other rule is word for word the same. And the second request on each subject
names the ten images that D-0050's answers used for it, and asks for none of them.

The fifth page then sets today's rewrite (D-0049, the second draw, which the friend has not seen) beside one poem of
the five, on the same eight subjects. The five come from the first requests, from the subject alone, if the tests
below hold, and otherwise from D-0050's answers. The salt `khalil-variety-1` draws the poem, since the judge has earned
no role, and the salt `khalil-page-5` orders each pair. Both poems are shown in Claude's marks.

He answers for each pair the judge's four questions (closer to the subject, better image, better language, better
poetry), and for each poem whether he would publish it as it is. A bayt gets a mark only when something in it is
wrong, so the page asks 48 answers of him instead of the fourth page's 112.

## What counts as success, written before the answers

The studio asks from the subject alone if:
- every request has at least two poems that pass whole, and at least 76 of the 80 pass (D-0050: 80);
- at most 30% of the pairs of poems on one subject open on the same word, and they share fewer than 0.375 halves.

It names the images already shown for a subject if at most 4 of the second requests' 40 images repeat one they were
told not to use, by Claude's reading, listed pair by pair in the report (19 of 40 when nothing was said).

After the fifth page:
- The studio asks for five poems, unless he names today's rewrite the better poetry in more pairs than the other, or
  the closer to the subject in at least two more.
- The judge may choose among poems if it names his better poem in at least six pairs, and in more pairs than a judge
  that always named the same way of asking (D-0050).
- The number of the 16 poems he would publish as they are is reported as it is, with no pass mark. It is one reader's.

## Why

- The question the studio needs answered is whether Claude can work from what the user types: a subject, a meter, a
  rhyme letter and a length. This asks exactly that.
- Naming the used images costs a few words of prompt and needs no second model.
- An absolute question tells something the pairs cannot: whether either poem is good.

## Why not

- Keeping the draft for its meter: the draft's meter is not what the poems keep, and the checker decides it anyway.
- Another model for the same requests (Sonnet 5.6 costs half, Fable 5.2 twice as much): worth trying once the way of
  asking is settled, so that only the model changes.
- Building the fifth page on the second requests' poems: they were pushed away from the first ten images, which a
  user's first request is not.

## Revisit when

The answers are in; the fourth page's marks say that Claude's poems should not be taken up at all (D-0049); or the
fifth page's marks are in.

## Results, 24 December 2026

**All tests passed** (`docs/measurements/2026-12-24-claude-alone-3.md`, $2.88). From the subject alone, all 80 poems pass
whole again. Of the 200 pairs of poems on one subject 4 open on the same word (2%), and they share no half. Of the
second requests' 40 images none repeats one of the ten they were told not to use, against 19 of 40 when nothing was said;
4 repeat an image of the first request of the same run, which they were not told of. Every pair counted is listed in the
reports, read by Claude.

So the studio asks Claude from the subject alone and names every image it has already shown for that subject, and the
fifth page (`docs/handoffs/khalil-review-5.html`) takes its other poem from this run's first requests.
