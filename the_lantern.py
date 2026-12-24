#!/usr/bin/env python3
"""The Lantern on Alder Pass — a very short, very cozy winter text adventure.

You are crossing a mountain pass in a rising storm, headed for the
Alder Pass lodge. There is one small puzzle (find light, find a friend)
and no way to lose. Pure stdlib.

    python the_lantern.py            # play
    python the_lantern.py --smoke    # scripted playthrough, self-test

Commands are plain words: north, look, take lantern, light lamp,
free the dog, help, wait, quit. Directions and "go <dir>" both work.
"""

import sys

# ---------------------------------------------------------------- world

ROOMS = {
    "trailhead": {
        "name": "The Trailhead",
        "desc": (
            "A wooden signpost leans in the snow, its arm pointing north toward "
            "the mountains. The last farmhouse lights are behind you, already "
            "softening. Snow is coming down in fat, unhurried flakes."
        ),
        "exits": {"north": "trail"},
        "items": [],
    },
    "trail": {
        "name": "The Snowline Trail",
        "desc": (
            "The treeline gives way to open slope. Wind combs the snow off the "
            "path in ribbons. To the west, dark pines. Farther west, the roof "
            "of a woodshed. North, the pass is a pale smear between two hills."
        ),
        "exits": {"south": "trailhead", "west": "pines", "northwest": "woodshed",
                  "north": "pass"},
        "items": [],
    },
    "pines": {
        "name": "The Dark Pines",
        "desc": (
            "Spruce branches heavy with snow close over the trail. It is dim "
            "here even at noon, and this is nearly dusk. Something pale hangs "
            "from a low branch at eye level."
        ),
        "exits": {"east": "trail"},
        "items": ["lantern"],
    },
    "woodshed": {
        "name": "The Woodshed",
        "desc": (
            "A squat shed of weathered planks, door ajar. Stacked firewood "
            "sleeps inside, dry as bread under the tarp. Someone left a tin "
            "box on the chopping block, and a box of matches stays with it."
        ),
        "exits": {"southeast": "trail"},
        "items": ["matches"],
    },
    "pass": {
        "name": "Alder Pass",
        "desc": None,  # dynamic: light-dependent
        "exits": {"south": "trail", "north": "lodge"},
        "items": ["dog"],
    },
    "lodge": {
        "name": "The Alder Pass Lodge",
        "desc": (
            "Warm amber squares of window light. A sleigh, well-used, rests "
            "under the eaves. The door stands open a hand's width, and the "
            "smell of woodsmoke and soup gets out."
        ),
        "exits": {},
        "items": [],
        "ending": True,
    },
}

ITEM_DESC = {
    "lantern": "A brass storm lantern, its chimney sooty but whole, a stub of candle inside.",
    "matches": "A tin of waterproof matches, half full. The woodshed kept its promise.",
    "dog": "A sled dog, tan and white, tangled in a drift and shivering. Her harness bell is buried somewhere under there.",
}

DARK_PASS = (
    "The pass swallows the world whole. You cannot see your own hands, let "
    "alone the path. Wind pushes against your chest like a slow animal. You "
    "need light before you go any farther."
)
LIT_PASS = (
    "Lamplight makes a small golden room in the storm; the snowflakes crossing "
    "it look like they're being handed out one at a time. A few paces off the "
    "trail, a drift has slumped over something that is very much alive: a sled "
    "dog, up to her shoulders in snow, whining softly."
)

TAKE_TEXT = {
    "lantern": "You ease the lantern off its hook. It weighs less than you expected, like a rumor of warmth.",
    "matches": "You pocket the matches. They feel officially, reassuringly heavy with possibility.",
}

# ---------------------------------------------------------------- state

def new_state():
    return {
        "room": "trailhead",
        "inv": set(),
        "lantern_lit": False,
        "dog_freed": False,
        "turns": 0,
        "quit": False,
        "ended": None,
    }


def carry(state, item):
    state["inv"].add(item)


def has(state, item):
    return item in state["inv"]


def room_items(state):
    r = ROOMS[state["room"]]
    out = []
    for it in r["items"]:
        if it == "dog" and state["dog_freed"]:
            continue
        if it in state["inv"]:
            continue
        out.append(it)
    return out


def storm_note(state):
    t = state["turns"]
    if t < 10:
        return ""
    if t < 25:
        return "\nThe storm has found its voice now; the wind holds a single low note."
    return "\nThe snow is coming down sideways. You would very much like soup."


# ---------------------------------------------------------------- rendering

def render(state):
    r = ROOMS[state["room"]]
    lines = [f"** {r['name']} **", ""]
    if state["room"] == "pass":
        if state["lantern_lit"]:
            lines.append(LIT_PASS)
        else:
            lines.append(DARK_PASS)
        if state["dog_freed"]:
            lines.append("The sled dog shakes herself off, bell-jangles, and falls in step beside you like a small deputy.")
    else:
        lines.append(r["desc"])

    items = room_items(state)
    if items:
        lines.append("")
        lines.append("You can see: " + ", ".join(items) + ".")

    exits = sorted(r["exits"])
    if exits:
        lines.append("")
        lines.append("Paths lead: " + ", ".join(exits) + ".")

    if has(state, "lantern") and not state["lantern_lit"] and state["room"] == "pass":
        lines.append("")
        lines.append("(The lantern is in your pack. It would not hurt to light it.)")

    if state["ended"]:
        lines.append("")
        lines.append(state["ended"])

    note = storm_note(state)
    if note:
        lines.append(note)
    return "\n".join(lines)


def intro(state):
    return "\n".join([
        "THE LANTERN ON ALDER PASS",
        "a very short winter story",
        "",
        "Dusk is coming on early. You have one errand left in the mountains:",
        "get to the Alder Pass lodge before the storm peaks. Snow is already",
        "softening under your boots. Type 'help' if you like; the mountain",
        "is patient.",
        "",
        render(state),
    ])


# ---------------------------------------------------------------- actions

def go(state, direction):
    r = ROOMS[state["room"]]
    dest = r["exits"].get(direction)
    if not dest:
        return "No path that way — only snow, and the snow says no."
    if state["room"] == "pass" and dest == "lodge" and not state["lantern_lit"]:
        return "It is far too dark to cross the pass. You'd walk straight into a drift, or worse. Find some light first."
    state["room"] = dest
    state["turns"] += 1
    if dest == "lodge":
        ending(state)
        return render(state)
    return render(state)


def ending(state):
    if state["dog_freed"]:
        state["ended"] = (
            "The host opens the door before you knock, as if she'd heard the bell "
            "from the kitchen. The dog is claimed in one heartbeat — turns out she "
            "belongs to the lodge — and fed in two. You dry by the fire with soup "
            "in both hands and watch the pass disappear entirely behind the glass. "
            "Somewhere in you, something cold quietly files its resignation.\n\n"
            "   *** THE WARM ENDING ***\n"
        )
    else:
        state["ended"] = (
            "The host takes your coat, notes the pass on her face, and sets soup "
            "down without asking if you're hungry; one never is, out in this. "
            "The fire is good and the armchair is better. Only, crossing the pass "
            "in the dark, you half-thought you heard a bell under the snow, and "
            "you never did stop to listen. The wind took it, probably. Or the wind "
            "was nothing at all.\n\n"
            "   *** THE QUIET ENDING — next time, stop and listen ***\n"
        )


def do_look(state):
    return render(state)


def do_take(state, what):
    items = room_items(state)
    if what in ("dog",):
        if state["room"] != "pass":
            return "There's no dog here."
        if not state["lantern_lit"]:
            return "Too dark to even find the dog, let alone help it."
        if not state["dog_freed"]:
            state["dog_freed"] = True
            return ("You use the lantern to pick your way into the drift and dig "
                    "with gloved hands, lifting armsful of snow. The bell comes free. "
                    "The dog stands, shakes, and presses her warm side against your leg "
                    "once, firmly, the way colleagues endorse each other.\n\n"
                    "She will follow you to the lodge. She has decided this.")
        return "She's already following you, thank you."
    if what not in items:
        return "You don't see that here."
    if what == "dog":
        return
    carry(state, what)
    return TAKE_TEXT[what] + "\n\n(taken: " + what + ")"


def do_light(state, what):
    if what not in ("lamp", "lantern", "light"):
        return "Light what? The storm has enough of its own."
    if not has(state, "lantern"):
        return "You have no lantern."
    if state["lantern_lit"]:
        return "It's already burning cheerfully."
    if not has(state, "matches"):
        return "No matches. The woodshed tin would be the place to look."
    state["lantern_lit"] = True
    return ("You strike a match — a whole flare of hiss and light — and the candle "
            "catches. The lantern's small gold room pushes back the storm by about "
            "six feet, which is, out here, an enormous distance.")


def do_examine(state, what):
    if what == "sign" or what == "signpost":
        return ("The signpost says, in several languages:\n\n"
                "    ALDER PASS LODGE — 2 MI — KEEP THE LIGHT BURNING\n\n"
                "The last line is underlined twice. Someone meant it.")
    if what in ITEM_DESC:
        return ITEM_DESC[what]
    if what in ("path", "trail"):
        return "Packed snow, faint with earlier boots. North."
    if what == "storm" or what == "snow":
        return "The snow is doing its best impression of applause. It is not, in fact, cold yet. That's coming."
    return "You look all around instead, which is never wasted."


def do_help(state):
    return ("Words the mountain understands: north/south/east/west/northwest, "
            "look, take <thing>, light lamp, examine <thing>, wait, quit.\n\n"
            "You cannot lose this story. There is no such thing as game over "
            "on a mountain in a snowstorm — only the long way around, and soup "
            "waiting at the end of it.")


def do_wait(state):
    state["turns"] += 1
    return ("You stand in the snow and let the storm go past without you for one "
            "breath. It's impressive, up close. Then it's your turn to keep moving.\n\n"
            + render(state))


def do_quit(state):
    state["quit"] = True
    return ("You turn back down the mountain. The lodge lights stay behind you, "
            "unclaimed, and the storm takes the trail footprints one by one.\n\n"
            "The mountain will hold your place. It's good at that.\n"
            "(You can always run it again.)")


# ---------------------------------------------------------------- loop

def handle(state, line):
    words = line.lower().replace(",", " ").split()
    if not words:
        return render(state)
    cmd, *rest = words
    arg = " ".join(rest)

    if cmd == "go" or cmd == "walk" or cmd == "move":
        cmd, arg = "goto", " ".join(rest)
    abbrev = {"n": "north", "s": "south", "e": "east", "w": "west",
              "nw": "northwest", "ne": "northeast",
              "sw": "southwest", "se": "southeast"}
    dirs = set(abbrev) | set(abbrev.values())
    if cmd in dirs:
        return go(state, abbrev.get(cmd, cmd))
    if cmd == "goto" and rest:
        return go(state, abbrev.get(rest[0], rest[0]))

    if cmd == "look" or cmd == "l":
        return do_look(state)
    if cmd == "take" or cmd == "get" or cmd == "grab" or cmd == "free" or cmd == "dig":
        if cmd in ("free", "dig") or arg in ("dog", "sled dog"):
            return do_take(state, "dog")
        target = arg.split()[-1] if arg else ""
        return do_take(state, target)
    if cmd == "light" or cmd == "strike":
        return do_light(state, arg or "lamp")
    if cmd in ("examine", "x", "read", "check"):
        return do_examine(state, arg)
    if cmd in ("i", "inv", "inventory", "pack"):
        if not state["inv"]:
            return "Your pack holds lint, optimism, and nothing else yet."
        things = sorted(state["inv"])
        lit = " (lit)" if state["lantern_lit"] and "lantern" in state["inv"] else ""
        listing = ", ".join(things) + lit
        return "In your pack: " + listing + "."
    if cmd == "wait" or cmd == "z":
        return do_wait(state)
    if cmd in ("quit", "q", "leave", "home"):
        return do_quit(state)
    if cmd in ("help", "h", "?"):
        return do_help(state)
    if cmd in ("again", "hello", "hi"):
        return "The mountain says nothing back, but warmly."
    return "The storm muffles that. Try: look, go north, take lantern, light lamp, help."


def play(stdin_line=input, echo=None):
    state = new_state()
    print(intro(state))
    while not state["quit"]:
        try:
            line = stdin_line("> ")
        except EOFError:
            print("\n(The trail goes quiet. Farewell.)")
            break
        if echo:
            echo(line)
        out = handle(state, line)
        print(out)
        if state["ended"]:
            break
    return state


# ---------------------------------------------------------------- smoke test

def smoke():
    """Scripted playthrough; asserts the warm ending is reachable."""
    script = [
        "north", "west", "take lantern", "east", "northwest", "take matches",
        "southeast", "light lamp", "north", "take dog", "north",
    ]
    state = new_state()
    transcript = [intro(state)]
    for line in script:
        out = handle(state, line)
        transcript.append(f"> {line}\n{out}")
    full = "\n".join(transcript)
    assert state["ended"], "story never reached an ending"
    assert "THE WARM ENDING" in full, "warm ending not reached"
    assert state["room"] == "lodge"
    assert not state["quit"]

    # quiet-ending path: skip the dog entirely
    s2 = new_state()
    for line in ["north", "west", "take lantern", "east", "northwest",
                 "take matches", "southeast", "light lamp", "north", "north"]:
        handle(s2, line)
    assert "THE QUIET ENDING" in s2["ended"], "quiet ending not reached"

    # dark-pass guard: without light, you can't cross
    s3 = new_state()
    handle(s3, "north")
    out = handle(s3, "north")  # trail -> pass, dark
    assert "dark" in out.lower() or "light" in out.lower()
    assert s3["room"] == "pass"
    out2 = handle(s3, "north")  # pass -> lodge should refuse
    assert s3["room"] == "pass", "crossed the dark pass by accident"

    print("SMOKE OK — warm ending, quiet ending, and dark-pass guard all verified.")
    print("--- sample transcript (first 30 lines) ---")
    for ln in full.splitlines()[:30]:
        print(ln)


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        smoke()
    else:
        play()