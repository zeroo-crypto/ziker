# ZIKer motion specification

Companion to `docs/PRD_APP_DESKTOP.md`. Every animation has a code. A code is finished when its entrance, its exit, and reduced motion have been checked on screen.

The **Status** column shows the state after stage U5 (December 28, 2026):
**Done** = matches the specification and has been checked. **Adjusted** = done, with the change written in the Movement column. **Not applicable** = the element no longer exists.

Most adjustments come from the one-window layout (PRD KT2): there is no wallpaper, and the bottom bar is attached inside the window at a height of 72 px. The results of checking each code are in section 8.

This document was translated from Indonesian. The app's interface is in Indonesian, so the names and texts of interface parts are translations.

## 1. Three kinds of movement

| Kind | Used when | Feel |
|---|---|---|
| **Slide** | Something arrives, leaves, or changes place | Fast at the start, soft at the end. Its direction explains where it came from and where it goes |
| **Tap** | The user presses something | Clearly shrinks right away when pressed, springs back when released |
| **Calm** | The cursor is over an element | Answers immediately and slightly. Moves once, then rests. Returns more slowly than it started |

General rules:

1. Tap feedback starts on `pointerdown`, not `click`.
2. Exits are faster than entrances, except for Calm.
3. Every animation can be interrupted and continues from the current position **and velocity**. It must not jump or stop first. The velocity of the finger on release is carried over too.
4. Calm never repeats endlessly. Repeating animations are only for processes that are running.
5. Animation does not delay work. Requests to the server are sent on press, not after the animation ends.
6. Calm is only active under `@media (hover: hover) and (pointer: fine)`.

## 2. Tokens

All tokens are in `motion.css`. Durations and curves must not be written anywhere else; `backend/tests/test_motion.py` guards this. `motion.js` reads the values through `ms()` and `curve()`.

```css
:root {
  /* Tap */
  --m-press: 90ms;
  --m-release: 420ms;
  /* Slide */
  --m-quick: 140ms;
  --m-base: 260ms;
  --m-slide: 480ms;
  --m-window: 600ms;
  /* Calm */
  --m-calm-in: 180ms;
  --m-calm-out: 380ms;
  --m-calm-delay: 40ms;
  --m-glyph: 600ms;       /* section 5 */
  --m-hand: 900ms;        /* D9, A1, A2 */
  /* Single purpose */
  --m-menu: 80ms;         /* M1 */
  --m-blink: 60ms;        /* M5 */
  --m-spot: 100ms;        /* N3 */
  --m-shake: 320ms;       /* P7 */
  --m-nudge: 280ms;       /* F2, G7 */
  --m-paper: 650ms;       /* I5 */
  --m-toast: 620ms;       /* N4, N11 */
  --m-toast-out: 280ms;   /* N5 */
  /* Repeating */
  --m-turn: 900ms;        /* F9 */
  --m-reload: 700ms;      /* S11 */
  --m-work: 1000ms;       /* D14, G5, P5 */
  --m-shimmer: 1400ms;    /* I3, A7 */
  /* Holding */
  --m-hold: 1200ms;       /* F10, A4 */
  --m-copied: 1500ms;     /* F12 */
  --m-patience: 200ms;    /* A7, I3 */
  /* Delay between parts, and the longest time for one sequence */
  --m-gap-list: 20ms;     /* W5, P16 */
  --m-gap-info: 25ms;     /* I4 */
  --m-gap-row: 30ms;      /* P11, A6, A8, G9 */
  --m-gap-file: 40ms;     /* P8 */
  --m-gap-part: 60ms;     /* L1, G4 */
  --m-gap-pane: 35ms;     /* P21, M7 */
  --m-sequence: 300ms;    /* P11, A6, G9 */
  /* Reduced motion */
  --m-fade: 120ms;

  --e-out: cubic-bezier(.22, 1, .36, 1);
  --e-in: cubic-bezier(.5, 0, .75, 0);
  --e-inout: cubic-bezier(.65, 0, .35, 1);
  --e-calm: cubic-bezier(.33, 0, .2, 1);

  /* Springs: damping, then stiffness. --e-glide, --e-spring, and --e-pop are calculated from these */
  --k-glide: 1 10;        /* no overshoot: pages, panels, lists */
  --k-spring: .7 8;       /* overshoots by 5%: highlights, dialogs, notifications, bottom bar */
  --k-pop: .5 12;         /* overshoots by 16%: released buttons, small icons */
}
```

Spring curves are written as `linear()` in `motion.css`, so CSS transitions can use them. When a movement is interrupted, `curve(name, velocity)` in `motion.js` calculates its curve again with the initial velocity. `test_motion.py` makes sure both use the same formula.

Limits for Calm: slide at most 4 px, rotate at most 6°, scale at most 1.12. The bottom bar icons and the G1 star may go further.

## 3. Helpers in `motion.js`

| Function | Task |
|---|---|
| `press(el)`, `release(el)` | Adds and removes the class `is-pressed`. Released on `pointerup`, `pointercancel`, when the cursor leaves, or when the window loses focus. A short tap stays visible for 90 ms. Supports Enter and Space |
| `calm(el)` | Plays the Calm animation once when the cursor enters. The play finishes even if the cursor has left |
| `enter(el, from)`, `leave(el, to)` | Arrive and leave. Always start from the current appearance, so they can be interrupted without jumping |
| `appear`, `vanish` | `enter` and `leave` that also remove and set `hidden`. The state changes immediately, only the appearance follows (class `leaving`) |
| `cascade(elements, from)` | Parts of the content arrive one after another (P21, M7) |
| `expand(el)`, `collapse(el)`, `reveal(el, open)` | Opens and closes the height of a `.fold` element. `collapse` removes the element from the DOM when finished |
| `flip(elements, change)` | Records positions, runs `change()`, then slides the elements from their old positions |
| `glide(highlight, target)` | One highlight that glides: D6, S1, F4, N3 |
| `swap(el, text)` | Replaces text with a crossfade without changing its place |
| `nudge`, `shake`, `bounce`, `pulse`, `spin` | Short movements in place: P7, F2, G7, D5, N10, S11 |
| `crossfade(apply, value)` | Crossfade of the whole screen (L3). Pressed again before it ends: reverses from that point |
| `perFrame(function)` | At most one calculation per frame: D1, I8, K3 |
| `setMotion(choice)`, `reduced()` | Sets the motion choice (L6), and answers whether motion is currently reduced |
| `closeCurtain()`, `setAsleep(yes)` | Called by `desktop/main.py` when the window closes (L2) and when it is minimized (section 7) |

`press` is attached by delegation on `document` for every `button`, `[role=menuitem]`, `.dropzone`, and `.popup`, so elements created later are covered too.

## 4. List of animations

### L. App

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| L1 | App opens | Slide | The title bar comes down 28 px, the bottom bar rises by its own height, then the page rises 26 px with scale 0.96 to 1. Delay between parts 60 ms. There is no wallpaper anymore | `slide`, `window`, `e-glide`, `e-spring` | Adjusted |
| L2 | App closes | Slide | All content shrinks to 0.98 and fades | `quick`, `e-in` | Done |
| L3 | Switch between light and dark mode | Slide | Crossfade of the whole screen. No element changes color on its own | `slide` | Done |
| L4 | Wallpaper | Calm | Color fields shift at most 8 px following the cursor. Stops when the app is not active | `calm-out` | Not applicable: there is no wallpaper |
| L5 | Menu bar dragged to move the window | Tap | Windows controls the cursor, because the title bar is the window's drag area. The content does not move on its own | — | Adjusted |
| L6 | Motion choice | — | The **Motion** tile in Control Center switches between Follow Windows, Full, and Reduced. If Windows has animations off and the user has not chosen yet, one notification offers **Turn on animations** | — | Done |

### W. Pages and window buttons

The page order follows the bottom bar: PDF Pages, Convert, Content, Agent, Audit Log, System Status.

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| W1 | Go to a page on the right | Slide | The new page comes in fully from the right and covers the old one, which moves back 30% to the left while dimming. The tool panel's contents trail slightly behind their page (P21) | `window`, `e-glide` | Done |
| W2 | Go to a page on the left | Slide | The reverse of W1 | `window`, `e-glide` | Done |
| W3 | Skip over several pages | Slide | Still one W1 or W2 movement. The pages in between are not shown | `window` | Done |
| W4 | Change page again before it ends | Slide | Turns from the current position and velocity to the last page chosen | `window` | Done |
| W5 | Sidebar between tool pages | Slide | The panel frame stays still. The tool list shifts 60 px and fades, coming in one after another with a delay of 20 ms | `slide`, `e-glide` | Done |
| W6 | Two-finger sideways swipe on a touchpad | Slide | The page follows the finger. Release after 11% of the width to change page, less than that returns. After 40% it changes immediately. The finger's velocity is carried over | `slide`, `e-glide` | Done |
| W7 | Change page through search or Spotlight | Slide | W1 or W2, then the tool highlight (S1) glides to its target | `window` | Done |
| W8 | App loses focus | Slide | The window buttons fade to gray. There is no wallpaper anymore | `base` | Adjusted |
| W9 | Window buttons | Calm | The symbols ×, −, + fade in on all three at once | `quick` | Done |
| W10 | Window buttons | Tap | Darken 15% when pressed | `press` | Done |
| W11 | Window maximized or resized | Slide | The layout follows the size directly. No artificial animation lags behind the window's edge | — | Done |

### D. Bottom bar

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| D1 | Cursor over the bottom bar | Calm | Icons grow up to 1.22 depending on the distance of the cursor, and the icons beside them make room. Icons stay inside the 72 px bar. The bar's width does not change | follows the cursor | Adjusted |
| D2 | Cursor leaves the bottom bar | Calm | All icons return together | `slide`, `e-spring` | Done |
| D3 | Name label | Calm | The name is always shown below the icon, so only its color fades | `quick` | Adjusted |
| D4 | Icon pressed | Tap | Darkens and scales to 0.84 | `press`, `release`, `e-pop` | Done |
| D5 | Page chosen | Tap | The icon bounces 8 px and then 3 px, so it stays inside the bar. Together with W1 or W2 | 600 ms + 260 ms | Adjusted |
| D6 | Active page dot | Slide | A light blue background **glides** from the old icon to the new one, stretching on the way. Replaces the dot | `slide`, `e-spring` | Adjusted |
| D7 | PDF Pages | Calm | Two sheets of paper open like a fan | `calm-in/out` | Done |
| D8 | Agent | Calm | The star turns 90°, the two dots pulse once | `calm-in/out` | Done |
| D9 | Audit Log | Calm | The clock hand makes one full turn | 900 ms, `e-calm` | Done |
| D10 | Settings | Calm | The gear turns 45°, overshoots a little, then settles | `calm-in/out`, `e-spring` | Done |
| D11 | Find tool | Calm | The magnifying glass tilts and moves in a small arc | `calm-in/out` | Done |
| D12 | Convert | Calm | Two arrows make a half circle around the sheet | `calm-in/out` | Done |
| D13 | Content | Calm | The pen writes one short line on the sheet | `calm-in/out` | Done |
| D14 | Process running on another page | repeating | A thin progress line below the icon. When finished, the icon bounces once without a second bounce | 1,000 ms | Adjusted |

### M. Menu bar and Control Center

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| M1 | Menu opens | Slide | Appears right when pressed, comes down 4 px | 80 ms | Done |
| M2 | Menu closes | Slide | Fades | `quick` | Done |
| M3 | Moving between menus | Slide | The contents change directly without closing first | 0 ms | Done |
| M4 | Menu item highlighted | Calm | The highlight moves directly. No delay, so it feels accurate | 0 ms | Done |
| M5 | Menu item chosen | Tap | The highlight blinks once, then the menu closes | 60 ms × 2 | Done |
| M6 | Menu titles and icons on the right | Calm, Tap | The background fades in, and gets stronger when pressed | `quick`, `press` | Done |
| M7 | Control Center opens | Slide | Grows from its icon: down 12 px, scale 0.8 to 1. Its tiles follow one after another | `window`, `e-spring` | Done |
| M8 | Control Center closes | Slide | Up 8 px, scale 0.92, and fades | `quick`, `e-in` | Done |
| M9 | Control Center tiles | Calm | 4% brighter, icon scale 1.12 | `calm-in/out`, `e-pop` | Done |
| M10 | Tile activated | Tap | Scale 0.94. The icon color fills from the center. The On/Off text changes with `swap` | `release`, `e-pop` | Done |
| M11 | Minute change on the clock | Slide | The old number rises, the new number comes in from below | `base` | Done |

### S. Sidebar and view buttons

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| S1 | Tool selection moves | Slide | One blue highlight **glides** to the new tool, instead of disappearing and appearing | `slide`, `e-spring` | Done |
| S2 | Cursor over a tool | Calm | Icon scale 1.1, name shifts 2 px, glyph moves once (section 5). Its background: S13 | `release`, `e-pop` | Done |
| S3 | Tool pressed | Tap | Scale 0.965, its icon 0.88 | `press`, `release` | Done |
| S4 | Search field focused | Slide | The focus ring expands. The icon shifts 1 px | `quick` | Done |
| S5 | Search results filter the list | Slide | Those that don't match close, the rest moves up with `flip`. Results from other pages come in below with their page name | `base` | Done |
| S6 | No results (E10) | Slide | The text fades in after the list closes | `base` | Done |
| S7 | Last tool restored when returning to a page | Slide | The highlight is already on that tool when the page comes in. It does not glide from the top | — | Done |
| S8 | List view to icon view | Slide | Every tool moves from its row to the grid with `flip` | `slide`, `e-inout` | Done |
| S9 | Inspector opens/closes | Slide | Slides from the right. The middle content adapts afterwards. Opened through the View menu | `slide`, `e-inout` | Adjusted |
| S10 | Inspector and reload buttons | Calm, Tap | Control Center button: background fades in, scale 0.86 when pressed. The reload button follows F7. The inspector button is now a menu choice | `quick`, `press` | Adjusted |
| S11 | Reload pressed | Tap | The icon turns until the data arrives, and stops upright | 700 ms per turn | Done |
| S12 | Toolbar title changes | Slide | The page name in the title bar changes with `swap`: the old one rises out, the new one comes in from below. The toolbar no longer exists | `quick` | Adjusted |
| S13 | Cursor highlight on the tool list | Calm | One gray highlight glides after the cursor from tool to tool, and fades when the cursor leaves. Not shown over the tool in use | `base`, `e-glide` | Done |

### P. Tool panel and files

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| P1 | Changing tools | Slide | The new panel's contents come in 26 px from below if the tool is below, from above if it is above (P21). The old panel disappears within 100 ms, so the texts don't overlap | `slide`, `e-glide` | Done |
| P2 | Panel header icon | Calm | The glyph moves once when the tool opens and on hover | section 5 | Done |
| P3 | File drop area | Calm | The outline turns blue, the + button scales to 1.12 | `calm-in/out`, `e-pop` | Done |
| P4 | File drop area | Tap | Scale 0.98, the + button 0.84 | `press`, `release` | Done |
| P5 | Files dragged over a tool page | Slide | The background turns light blue, the dashed line moves slowly, the + button comes down to meet them | `base` | Done |
| P6 | Files dropped and accepted | Slide | A document icon lands from the drop point on the file row | `slide`, `e-out` | Done |
| P7 | Files rejected | Slide | The area moves left and right 6 px twice. The reason appears below it | 320 ms | Done |
| P8 | Files added | Slide | The row expands its height and fades in. Delay between rows 40 ms, at most 6 | `base` | Done |
| P9 | **File removed** | Slide | The row slides 24 px to the left, fades, then its height closes. Other rows move up with `flip` | `base`, `e-in` then `e-out` | Done |
| P10 | **Last file removed** | Slide | P9, then the list closes, the action button fades to inactive, the inspector becomes empty again (I2) | `base` | Done |
| P11 | Clear List | Slide | All rows leave one after another from the bottom, delay 30 ms, at most 300 ms in total | `quick` | Done |
| P12 | File order up/down | Slide | Two rows swap places. The one being moved is on top | `base`, `e-inout` | Done |
| P13 | Small buttons in a file row | Calm, Tap | The background fades in, scale 0.82 when pressed | `quick`, `press` | Done |
| P14 | File row | Calm | Background 3% brighter, document icon tilts 6° and scales to 1.08 | `calm-in/out`, `e-pop` | Done |
| P15 | Hints and extra fields | Slide | `expand` and `collapse` | `base` | Done |
| P16 | Page thumbnails appear | Slide | Fade in one after another, delay 20 ms, at most 12. The frame and number are there first, the image follows | `base` | Done |
| P17 | Page marked for deletion | Tap | Scale 0.94, dims to 40%, a cross is drawn. In Extract: a blue frame and a check mark, without dimming | `release` | Done |
| P18 | Page unmarked | Tap | The reverse of P17 | `quick` | Done |
| P19 | Page dragged to reorder | Slide | Lifts to scale 1.04 with a shadow. Other pages make room with `flip`. With the keyboard: Space lifts and drops, arrows move, Esc cancels | `base` | Done |
| P20 | Page | Calm | Rises 4 px | `release`, `e-pop` | Done |
| P21 | Tool panel contents | Slide | The header, drop area, fields, and buttons arrive one after another with a delay of 35 ms, from the direction their panel comes from | `slide`, `window`, `e-glide` | Done |
| P22 | Large page changes (Crop Margins, Sign, Fill In Forms, Redact) | Slide | The new sheet comes in 50 px from the direction of its page. While its image loads, the old sheet dims | `slide`, `e-glide` | Done |
| P23 | Marked box | Tap | Follows the cursor without delay. The corners and delete button fade in on hover. A box made with the button appears with scale 0.8 to 1, and a deleted one shrinks to 0.9 | `quick`, `e-pop` | Done |
| P24 | Signature appears on the page | Tap | Scale 0.8 to 1 after the first stroke ends. The stroke itself follows the cursor without delay | `slide`, `e-pop` | Done |

### F. Forms and buttons

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| F1 | Text field focused | Slide | A blue ring expands from 0 to 3 px | `quick` | Done |
| F2 | Invalid input | Slide | The field moves 4 px twice, red border, the reason expands below it | 280 ms | Done |
| F3 | Choice menu (`select`) | Calm, Tap | Brighter background, the arrow shifts 1 px when pressed | `quick`, `press` | Done |
| F4 | Segmented control for the rotation angle | Slide | A white capsule **glides** under the choice | `slide`, `e-spring` | Done |
| F5 | Number format chips | Calm, Tap | The color fades in, scale 0.92. The field's value changes with `swap` | `calm-in/out`, `press` | Done |
| F6 | Buttons | Calm | Rise 1 px. The main button also gets 7% brighter with a blue shadow | `calm-in/out`, `e-pop` | Done |
| F7 | All buttons | Tap | Scale 0.94 when pressed, springs back when released | `press`, `release`, `e-pop` | Done |
| F8 | Button becomes active | Slide | The color fades from gray to blue | `base` | Done |
| F9 | Processing | repeating | The text changes with `swap`, a progress circle is shown. The width is fixed | 900 ms per turn | Done |
| F10 | Succeeded | Slide | The circle becomes a check mark that is drawn, holds for 1.2 seconds, then returns | `slide` | Done |
| F11 | Failed | Slide | The button turns red and a cross is drawn as in F10. The button can be pressed again right away, and looks ready again after 1.2 seconds. A failure notification appears (N4) | `slide`, `base` | Done |
| F12 | Copy Text | Tap | The text changes to "Copied" with a check mark for 1.5 seconds | `quick` | Done |
| F13 | Text result box | Slide | `expand`, then the text fades in | `slide` | Done |
| F14 | Switch | Tap | The knob slides with a spring and shrinks when pressed. Its color fades to green | `release`, `e-pop` | Done |

### I. Inspector

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| I1 | Preview changes | Slide | The new sheet comes in from the right on top of the old one | `slide`, `e-out` | Done |
| I2 | Back to empty | Slide | The sheet falls 12 px and fades, the empty paper appears | `base` | Done |
| I3 | Preview loading | repeating | A slow shimmer on the paper's lines | 1,400 ms | Done |
| I4 | Information values | Slide | `swap` per row, delay 25 ms | `quick` | Done |
| I5 | Rotate page | Slide | The paper turns in the shortest direction and springs a little. The degrees change along with it | 650 ms, `e-spring` | Done |
| I6 | Watermark | Slide | Text, opacity, and size change smoothly while typing | `quick` | Done |
| I7 | Page numbers | Slide | The sample number changes with `swap` | `quick` | Done |
| I8 | Preview paper | Calm | Tilts at most 4° following the cursor, the shadow shifts | `calm-in/out` | Done |

### G. Agent

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| G1 | Example commands | Calm | The background fades in, the star turns 90°, the text shifts 3 px | `slide`, `e-spring` | Done |
| G2 | Example command chosen | Tap | Scale 0.965, the instruction field fills with `swap` | `press`, `base` | Done |
| G3 | Empty state (E8) | Calm | The Agent icon moves as in D8 on hover | `calm-in/out` | Done |
| G4 | Plan made | Slide | The empty state fades, the steps come in one after another, delay 60 ms, at most 8 | `slide` | Done |
| G5 | Step running | repeating | The number pulses, a progress line fills | 1,000 ms | Done |
| G6 | Step finished | Slide | The number becomes a drawn check mark, in green, then the next step starts | `base` | Done |
| G7 | Step failed | Slide | The number becomes a cross, the row moves 4 px twice, the reason expands | 280 ms | Done |
| G8 | Result card | Slide | `expand`, then fades in | `slide` | Done |
| G9 | Delete plan | Slide | The steps leave one after another, the empty state returns | `quick` | Done |
| G10 | Step | Calm | Background 3% brighter | `calm-in/out` | Done |

### A. Audit Log and Settings

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| A1 | Empty state (E9) | Slide | The clock icon fades in, its hand turns once | `slide` | Done |
| A2 | Empty state icon | Calm | The hand turns once on hover | 900 ms | Done |
| A3 | First record comes in | Slide | The empty state fades, the table header comes down, the row comes in | `slide` | Done |
| A4 | New record | Slide | The row expands at the very top with a blue highlight that fades over 1.2 seconds | `base` | Done |
| A5 | Row | Calm | The background fades in | `calm-in/out` | Done |
| A6 | Log cleared | Slide | Rows fade from the bottom, at most 300 ms in total, then A1 | `quick` | Done |
| A7 | Data loading | repeating | Skeleton rows shimmer. Only shown if it takes longer than 200 ms | 1,400 ms | Done |
| A8 | Settings opens | Slide | Rows come in 36 px from the direction of the page, one after another with a delay of 30 ms | `slide`, `e-glide` | Done |
| A9 | Status badge changes | Tap | Scale 0.8 to 1 with the new color | `slide`, `e-pop` | Done |

### N. Spotlight, dialogs, and notifications

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| N1 | Spotlight opens | Slide | Scale 0.9 to 1, down 16 px | `slide`, `e-spring` | Done |
| N2 | Spotlight closes | Slide | Scale to 0.98 and fades | `quick`, `e-in` | Done |
| N3 | Spotlight selection moves | Slide | The highlight glides. The box height follows the number of results | 100 ms | Done |
| N4 | Notification comes in | Slide | From the right, springs a little. Older notifications move down with `flip` | 620 ms, `e-spring` | Done |
| N5 | Notification leaves | Slide | To the right, the rest moves up | 280 ms, `e-in` | Done |
| N6 | Notification | Calm | The countdown stops, the close button fades in | `calm-in` | Done |
| N7 | Notification dragged with the cursor | Slide | Follows the cursor. Release after 80 px to close, less than that returns | `base` | Done |
| N8 | Dialog opens | Slide | The background dims, the box rises 18 px with scale 0.88 to 1 | `window`, `e-spring` | Done |
| N9 | Dialog closes | Slide | Scale to 0.94, down 8 px, and fades together with the background | `quick`, `e-in` | Done |
| N10 | Click outside a confirmation dialog | Tap | The box pulses to 1.03 once. The dialog does not close | `base` | Done |
| N11 | Dialog icon | Slide | The save arrow comes down once. The exclamation mark wobbles once | 620 ms | Done |
| N12 | Backdrop behind a layer | Slide | The page becomes blurred and slightly dim while search, Control Center, a dialog, or a Windows dialog is above it. The title bar stays sharp, because its window buttons still work. The blur value is fixed; only its opacity is animated | `base`, `e-glide` | Done |

### K. Keyboard and scrolling

| Code | Element | Kind | Movement | Token | Status |
|---|---|---|---|---|---|
| K1 | Keyboard focus ring | Slide | Appears directly so it is easy to follow | 0 ms | Done |
| K2 | Enter or Space on a button | Tap | Same as F7 | `press`, `release` | Done |
| K3 | Scroll bar | Calm | Appears while scrolling, widens on hover, fades after 1 second | `calm-in/out` | Done |
| K4 | Edge of a scrollable list | Slide | A fine line appears at the top when the content is scrolled | `quick` | Done |

## 5. Tool glyph movements

Used by S2 and P2. One play takes 600 ms with `--e-calm`, then rests. A cursor that leaves early does not cut the play short. Glyphs in the sidebar only start after the cursor has rested for 40 ms, so the list doesn't get busy when the cursor passes over it.

| Tool | Movement | Status |
|---|---|---|
| Merge PDF | Two paths close in on the center, then the arrow moves forward | Done |
| Split PDF | Two branches move apart | Done |
| Compress PDF | Two arrows press on the middle line, the line shortens a little | Done |
| Rotate Pages | The arrow makes one full turn, overshoots by 8° and returns | Done |
| Reorder Pages | The arrows rise and fall in turn | Done |
| Delete Pages | The minus sign gets thicker, the sheet comes down 1 px | Done |
| Extract Pages | The arrow leaves to the upper right, then returns | Done |
| Watermark | The drop falls and makes a small bounce | Done |
| Page Numbers | The vertical and horizontal lines shift in opposite directions | Done |
| Metadata | The label swings from its hole | Done |
| PDF to Images | The mountain rises, the sun follows | Done |
| Images to PDF | The image shrinks into the sheet | Done |
| Extract Text | The letter T is drawn from top to bottom | Done |
| Local OCR | The scan line moves from the top to the bottom of the frame | Done |
| Word to PDF | The letter W is drawn again | Done |
| PDF to Word | A large letter W is drawn from left to right | Done |
| PDF to Excel | Two table lines shift in turn | Done |
| Crop Margins | Two corners move apart, then return | Done |
| Sign | The stroke is drawn from left to right | Done |
| Fill In Forms | The line shortens, then a check mark is drawn | Done |
| Repair PDF | The wrench swings | Done |
| Redact | A thick line is drawn from left to right | Done |
| Lock PDF | The padlock closes, its keyhole gets thicker | Done |
| Unlock | The padlock opens at an angle | Done |

## 6. Reduced motion

The default follows "Animation effects" in Windows. The user's choice in the **Motion** tile (L6) wins over Windows, in both directions, and is remembered, also in the desktop app.

Until T6, the Windows setting always won. On a computer with Windows animations off, the app then felt stiff without explanation, and the user could not turn them on.

| Kind | Replacement |
|---|---|
| Slide | A 120 ms fade without movement |
| Tap | Only a color change |
| Calm | Does not move. The highlight color stays |
| Repeating | Status text. The progress circle becomes a fading dot |
| Dock bounce, Dock magnification, L4, W6, I8 | Turned off. W1 and W2 become fades |

The state lives in only one place: the `data-motion` attribute on `<html>`, which is set before the page is drawn. All movement rules in `motion.css` are inside `html:not([data-motion="reduced"])`, and `play()` in `motion.js` strips movement from everything it runs. Sequence delays become zero.

## 7. Performance limits

1. Animate only `transform`, `opacity`, `clip-path`, and `filter`, on small elements. For height, use `flip` or `grid-template-rows`. Exceptions that only repaint and don't change the layout: colors, the focus ring (`box-shadow`), and the P5 dashed line (`stroke-dashoffset`).
2. Do not change the value of `backdrop-filter` during an animation. At most 4 glass surfaces are visible at once. Pages that are not shown use `display: none` after their animation ends.
3. Set `will-change` when an animation starts and remove it when it ends.
4. The bottom bar icon magnification (D1), paper tilt (I8), and scroll bar (K3) are calculated once per frame through `requestAnimationFrame`.
5. Stop all repeating animations when the app is minimized. WebView2 still considers its page visible, so `desktop/main.py` tells the page through `setAsleep()`.
6. Test W1, D1, and S8 for 10 seconds. There must be no task above 50 ms. Results of December 27, 2026 in the desktop app, with 8 files open: no long tasks, a median frame interval of 16.7 ms, and 95% of frames below 17 ms in all three.

## 8. Checklist for stages T4 and T5

Checked on December 27, 2026. What the columns mean, and how they were checked:

| Column | What is checked | How |
|---|---|---|
| In, out | Entrance and exit both exist, with the right property, direction, and distance | The action is run in Chromium, then every movement that really runs is read from the browser as it starts |
| Fast repeat | Pressing repeatedly and fast doesn't pile up or jump | The action is repeated 4 to 12 times about 45 ms apart. Afterwards the position, size, and opacity of every element must be the same as before, with no leftover elements |
| Light, dark | Works in both modes | The first check is repeated in dark mode |
| Keyboard | Works with the keyboard | The same action is run with only the keyboard. "–" means the movement is only for the cursor or is started by the app itself |
| Reduced | Reduced motion follows section 6 | The same check with that mode on: nothing changes place, every fade takes at most 120 ms |
| Token | Durations and curves come from tokens | The values read in the browser are compared with their tokens. `test_motion.py` rejects values written directly |

L2, repeating animations while minimized, and section 7 item 6 were checked in the real desktop app. Images from the middle of the movements W1, W5, S8, P7, P8, P9, I1, I2, I5, N4, N8, and D6 were looked at one by one.

| Code | In, out | Fast repeat | Light, dark | Keyboard | Reduced | Token | Result |
|---|---|---|---|---|---|---|---|
| L1 | [x] | – | [x] | – | [x] | [x] | Adjusted |
| L2 | [x] | – | [x] | – | [x] | [x] | Done |
| L3 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| L4 | – | – | – | – | – | – | Not applicable |
| L5 | [x] | – | [x] | – | [x] | [x] | Adjusted |
| L6 | – | [x] | [x] | [x] | [x] | – | Done |
| W1 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| W2 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| W3 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| W4 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| W5 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| W6 | [x] | [x] | [x] | – | [x] | [x] | Done |
| W7 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| W8 | [x] | [x] | [x] | – | [x] | [x] | Adjusted |
| W9 | [x] | [x] | [x] | – | [x] | [x] | Done |
| W10 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| W11 | [x] | – | [x] | – | [x] | [x] | Done |
| D1 | [x] | [x] | [x] | – | [x] | [x] | Adjusted |
| D2 | [x] | [x] | [x] | – | [x] | [x] | Done |
| D3 | [x] | [x] | [x] | – | [x] | [x] | Adjusted |
| D4 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| D5 | [x] | [x] | [x] | [x] | [x] | [x] | Adjusted |
| D6 | [x] | [x] | [x] | [x] | [x] | [x] | Adjusted |
| D7 | [x] | [x] | [x] | – | [x] | [x] | Done |
| D8 | [x] | [x] | [x] | – | [x] | [x] | Done |
| D9 | [x] | [x] | [x] | – | [x] | [x] | Done |
| D10 | [x] | [x] | [x] | – | [x] | [x] | Done |
| D11 | [x] | [x] | [x] | – | [x] | [x] | Done |
| D12 | [x] | [x] | [x] | – | [x] | [x] | Done |
| D13 | [x] | [x] | [x] | – | [x] | [x] | Done |
| D14 | [x] | [x] | [x] | – | [x] | [x] | Adjusted |
| M1 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| M2 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| M3 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| M4 | [x] | – | [x] | [x] | [x] | [x] | Done |
| M5 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| M6 | [x] | [x] | [x] | – | [x] | [x] | Done |
| M7 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| M8 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| M9 | [x] | [x] | [x] | – | [x] | [x] | Done |
| M10 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| M11 | [x] | [x] | [x] | – | [x] | [x] | Done |
| S1 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| S2 | [x] | [x] | [x] | – | [x] | [x] | Done |
| S3 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| S4 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| S5 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| S6 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| S7 | [x] | – | [x] | [x] | [x] | [x] | Done |
| S8 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| S9 | [x] | [x] | [x] | [x] | [x] | [x] | Adjusted |
| S10 | [x] | [x] | [x] | – | [x] | [x] | Adjusted |
| S11 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| S12 | [x] | [x] | [x] | [x] | [x] | [x] | Adjusted |
| S13 | [x] | [x] | [x] | – | [x] | [x] | Done |
| P1 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P2 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P3 | [x] | [x] | [x] | – | [x] | [x] | Done |
| P4 | [x] | [x] | [x] | – | [x] | [x] | Done |
| P5 | [x] | [x] | [x] | – | [x] | [x] | Done |
| P6 | [x] | [x] | [x] | – | [x] | [x] | Done |
| P7 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P8 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P9 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P10 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P11 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P12 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P13 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P14 | [x] | [x] | [x] | – | [x] | [x] | Done |
| P15 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P16 | [x] | [x] | [x] | – | [x] | [x] | Done |
| P17 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P18 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P19 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P20 | [x] | [x] | [x] | – | [x] | [x] | Done |
| P21 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| P22 | [x] | [x] | [x] | [x] | – | [x] | Done |
| P23 | [x] | [x] | [x] | [x] | – | [x] | Done |
| P24 | [x] | [x] | [x] | – | – | [x] | Done |
| F1 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F2 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F3 | [x] | [x] | [x] | – | [x] | [x] | Done |
| F4 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F5 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F6 | [x] | [x] | [x] | – | [x] | [x] | Done |
| F7 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F8 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F9 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F10 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F11 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F12 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F13 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| F14 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| I1 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| I2 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| I3 | [x] | – | [x] | – | [x] | [x] | Done |
| I4 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| I5 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| I6 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| I7 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| I8 | [x] | [x] | [x] | – | [x] | [x] | Done |
| G1 | [x] | [x] | [x] | – | [x] | [x] | Done |
| G2 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| G3 | [x] | [x] | [x] | – | [x] | [x] | Done |
| G4 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| G5 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| G6 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| G7 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| G8 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| G9 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| G10 | [x] | [x] | [x] | – | [x] | [x] | Done |
| A1 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| A2 | [x] | [x] | [x] | – | [x] | [x] | Done |
| A3 | [x] | [x] | [x] | – | [x] | [x] | Done |
| A4 | [x] | [x] | [x] | – | [x] | [x] | Done |
| A5 | [x] | [x] | [x] | – | [x] | [x] | Done |
| A6 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| A7 | [x] | [x] | [x] | – | [x] | [x] | Done |
| A8 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| A9 | [x] | [x] | [x] | – | [x] | [x] | Done |
| N1 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| N2 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| N3 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| N4 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| N5 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| N6 | [x] | [x] | [x] | – | [x] | [x] | Done |
| N7 | [x] | [x] | [x] | – | [x] | [x] | Done |
| N8 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| N9 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| N10 | [x] | [x] | [x] | – | [x] | [x] | Done |
| N11 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| N12 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| K1 | [x] | – | [x] | [x] | [x] | [x] | Done |
| K2 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| K3 | [x] | [x] | [x] | [x] | [x] | [x] | Done |
| K4 | [x] | [x] | [x] | [x] | [x] | [x] | Done |

**Stage U1 (December 28, 2026)** changed the size and feel of many movements. Checked again: W1, W2, W5, P1, and M7 were viewed frame by frame; all pages, tools, dialogs, and tiles were pressed repeatedly and fast in light, dark, and reduced mode, then compared with their resting state; 15 tools and the agent flow were run again; section 7 item 6 was measured again in the desktop app. Other codes that only changed tokens were not checked one by one again.

Fifteen glyphs in section 5 were checked the same way: each one plays once for 600 ms with `--e-calm`, and does not move when motion is reduced.

New animations added outside this list must be given a code and recorded here.
