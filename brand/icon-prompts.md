# eyeball icon set: prompts

How to use: paste the **master prompt** first in the other project. Then paste the 16 icon
prompts, all at once or a few at a time. Bring back the SVG code it gives you (or the .svg files)
and Claude Code will put them on the site.

---

## Master prompt (paste this first)

You are designing a small, consistent icon set for **eyeball** (eyeball.observer), a website that
ranks which football (soccer) matches are worth watching, scoring each 0 to 100 with the reason in
one line. Its audience is football fans on their phones, many of them arriving from TikTok and
Instagram. The icons replace emojis that currently look generic and "AI-made". The goal is a set
that looks drawn by one hand, for this brand, and feels at home next to the logo.

### The brand
- **Logo:** a classic football whose centre patch is an eye with an emerald iris. It is drawn
  in flat shapes with confident, rounded strokes (round line caps, round joins), with no
  gradients and no shadows.
- **Feel:** a night match under floodlights; a chalk-drawn tactics board; the confident,
  slightly chunky lettering of the wordmark (Bricolage Grotesque, extra bold). Friendly and
  sporty, sharp-eyed, a little playful. Not corporate, not cute, not cartoonish, not 3D.
- **Colours (for your information; the icons themselves are one colour, see below):** night
  #0F1A14 background, chalk #F2EFE6 text, emerald #129A55 accent, gold #E8B931 for favourites,
  coral #FF6B5E for live and alerts.

### Visual rules for every icon
1. **Outline style:** strokes only, no fills, except small solid dots (e.g. a ball, a player
   marker, a pupil) and the red card, which may be a solid shape.
2. **One stroke width for the whole set: 2 px** on the 24 px grid. Round caps, round joins.
3. **Grid:** 24 × 24, with a 2 px safe margin, so drawing stays inside 2 to 22 on both axes.
   Optical size: the icons should look equally heavy side by side.
4. **Simple enough to read at 16 px:** at most about 5 to 7 strokes, no detail smaller than 2 px,
   with gaps between lines of at least 2 px.
   Lesson from the first set: on the site these show at about 16 to 18 px. Dots must be at
   least r=2, arrowheads at least 3 units per side, and no more than three separate parts,
   or the icon turns to mush.
5. Geometric and slightly rounded (corner radius about 2 px on rectangles), echoing the logo's
   pentagons and the eye shape where it fits naturally. No text and no letters inside icons.
6. Football-literate: where an idea can be shown with something from football (a pitch,
   a tactics board, player dots, arrows of movement, a ball, a card), prefer that over generic
   symbols.

### Technical rules (so the icons drop straight into the website)
- Output **plain SVG code** for each icon, each in its own ```svg code block, preceded by its
  file name on its own line.
- Root element exactly in this form:
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">`
- **No colours anywhere.** Use only `currentColor` (via the root's stroke, or
  `fill="currentColor"` on the few solid shapes). The website colours each icon itself (chalk,
  gold, emerald, red).
- Only these elements: `path`, `circle`, `ellipse`, `rect`, `line`, `polyline`, `polygon`, `g`.
- **Not allowed:** `<style>`, `class`, `id`, `<defs>`, gradients, masks, clip paths, filters,
  `<text>`, images, `transform` on the root, comments, metadata, or `xmlns:xlink`.
- Round coordinates to at most 2 decimals. Keep each file under 1 KB.
- After the code blocks, show the whole set together once as a single preview SVG (a 4 × 4 grid
  of the 16 icons, each at 48 px, chalk #F2EFE6 on night #0F1A14) so consistency can be checked
  at a glance. This preview is only for review and is not used on the site.

### Consistency check before you answer
Look at all 16 side by side. Do they share the same stroke width, corner rounding and visual
weight? Does any one look busier, thinner or more literal than the others? Fix it before
answering.

---

## The 16 icons

Each prompt names the file, says where the icon appears on the site and what it must say, and
gives a starting idea. Better ideas are welcome if they follow the master prompt.

### Interface

**1. `tv.svg`**
Where: next to the country picker, and on every match card before the channel names ("DAZN ·
Canal+"). Means "where to watch on TV".
Idea: a TV screen with rounded corners and a small stand. Optionally a tiny pitch line on the
screen. It must not look like a computer monitor.

**2. `star.svg`**
Where: the favourite-teams button, and before a favourite team's name in lists and cards.
The site colours it gold. Means "favourite".
Idea: a five-point star with rounded points, outline only. It must read clearly at 14 px next
to text.

**3. `account.svg`**
Where: the account button in the header (sign in to save your settings). Means "your account".
Idea: a person (head and shoulders) inside a circle. Or, more on-brand, the eye shape from the
logo inside a circle. It must still read as "account".

**4. `feed.svg`**
Where: the "My Feed" button and its quiz card. My Feed is a set of dials: how much you care about
big matches, title races, goals, rivalries and so on, which re-ranks the matches.
Idea: three horizontal slider lines with knobs at different positions (a mixing desk). Avoid
stars, sparkles and magic wands.

**5. `style.svg`**
Where: the "My Style" button and its quiz card. My Style is about how you like football to be
played (possession, pressing, counter-attacks, and so on).
Idea: a tactics board, meaning a rounded rectangle pitch with a halfway line, two or three
player dots and one curved arrow. Avoid paint palettes.

**6. `competitions.svg`**
Where: the "All competitions" filter button (choose which leagues and cups to show).
Idea: a small trophy (cup with two handles and a base), simple enough to read at 16 px.

**7. `chevron-down.svg`**
Where: after the label of the competitions filter button, meaning "opens a menu".
Idea: a simple down chevron, centred, about 12 px wide on the grid, the same stroke as the
others.

**8. `calendar.svg`**
Where: "Add the whole season to my calendar" on a team's page.
Idea: a calendar page with two rings at the top and a small 2 × 2 grid of dots, or one dot
marked as a match day.

### Styles of play (shown together in a list, so they must read as one family)

**9. `style-possession.svg`**: Possession & control (tiki-taka, patient build-up).
Idea: three player dots in a triangle joined by short passing lines, with a ball dot in the
middle or on one dot.

**10. `style-press.svg`**: High press & transition (win the ball high, attack fast).
Idea: two or three short arrows converging on a ball dot from different sides.

**11. `style-low-block.svg`**: Low block & counter (compact, deep, strike on the break).
Idea: a compact wall, either two tight rows of player dots near a goal line or a low brick
wall, with one long arrow going away from it (the counter).

**12. `style-direct.svg`**: Direct & physical (long balls, duels, set pieces).
Idea: one long curved arc (a long ball) from bottom left to top right, ending in a ball dot.

**13. `style-chaos.svg`**: All-out attack (open games, risks at both ends).
Idea: three or four arrows all pushing forward, slightly fanned out, perhaps with one arrow
pointing back to show risk at both ends.

**14. `style-pragmatic.svg`**: Pragmatic (adapt, control risk, manage the game).
Idea: a chess knight in profile, simplified to a few strokes; or a balance scale.

### Live match events (small, next to a player's name and the minute)

**15. `goal.svg`**: a goal was scored.
Idea: a football. A circle with a central pentagon patch and short seam lines, echoing the
logo's ball but much simpler. It must read at 14 px.

**16. `red-card.svg`**: a player was sent off.
Idea: a referee's card, a rounded rectangle tilted about 12°, drawn as a **solid** shape
(`fill="currentColor"`, no stroke). The site colours it red.
