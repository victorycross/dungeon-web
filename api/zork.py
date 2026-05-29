#!/usr/bin/env python3
"""
ZORK: THE GREAT UNDERGROUND EMPIRE
A terminal text adventure in the 1980 Infocom tradition.

Run:  python3 zork.py
Save: type SAVE        Restore: type RESTORE
Help: type HELP        Quit:    type QUIT
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import random
import sys
import textwrap

SAVE_FILE = os.path.expanduser("~/.zork_save.json")
COLS = 72
MAX_SCORE = 616  # mainframe parity


# =====================================================================
#  ROOMS
# =====================================================================
ROOMS = {

    # ---------------- Region 1: Above ground ----------------
    "west_of_house": {
        "name": "West of House",
        "desc": ("You are standing in an open field west of a white house, "
                 "with a boarded front door. There is a small mailbox here. "
                 "A rubber mat lies by the door."),
        "exits": {"n": "north_of_house", "s": "south_of_house",
                  "e": "front_door", "w": "forest_path"},
        "items": ["mailbox", "welcome_mat"],
    },
    "front_door": {
        "name": "Front Door",
        "desc": ("The front door of the house is boarded shut. Rusted nails "
                 "hold thick planks across the entrance."),
        "exits": {"w": "west_of_house", "n": "north_of_house", "s": "south_of_house"},
        "items": [],
    },
    "north_of_house": {
        "name": "North of House",
        "desc": ("You are facing the north side of a white house. There is "
                 "no door here, and all the windows are boarded up. A "
                 "narrow path winds north into the trees."),
        "exits": {"w": "west_of_house", "e": "behind_house", "n": "forest_clearing"},
        "items": [],
    },
    "south_of_house": {
        "name": "South of House",
        "desc": ("You are facing the south side of a white house. There is "
                 "no door here, and all the windows are boarded."),
        "exits": {"w": "west_of_house", "e": "behind_house"},
        "items": [],
    },
    "behind_house": {
        "name": "Behind House",
        "desc": ("You are behind the white house. A path leads into the "
                 "forest to the east. A small kitchen window stands ajar."),
        "exits": {"n": "north_of_house", "s": "south_of_house",
                  "e": "forest_east", "w": "kitchen"},
        "items": [],
    },
    "kitchen": {
        "name": "Kitchen",
        "desc": ("You are in the kitchen of the white house. A table seems "
                 "to have been used recently for the preparation of food. A "
                 "passage leads west, a dark staircase climbs up, and a "
                 "small open window leads east."),
        "exits": {"e": "behind_house", "w": "living_room", "u": "attic"},
        "items": ["bottle", "sandwich_bag", "garlic"],
    },
    "living_room": {
        "name": "Living Room",
        "desc": ("You are in the living room. There is a doorway east, a "
                 "wooden door with strange gothic lettering west (which "
                 "appears nailed shut), a trophy case, and a large oriental "
                 "rug in the centre of the room."),
        "exits": {"e": "kitchen", "d": "cellar"},
        "items": ["lantern", "sword", "trophy_case", "rug"],
    },
    "attic": {
        "name": "Attic",
        "desc": ("This is the attic. The only exit is a stairway leading "
                 "down. A large coil of rope is in the corner."),
        "exits": {"d": "kitchen"},
        "items": ["rope", "knife"],
    },

    # Forest
    "forest_path": {
        "name": "Forest Path",
        "desc": ("This is a path winding through a dimly lit forest. The "
                 "path heads north-south here. One particularly large tree "
                 "with some low branches stands at the edge of the path."),
        "exits": {"e": "west_of_house", "n": "forest_clearing",
                  "s": "forest_south", "u": "tree_top"},
        "items": [],
    },
    "tree_top": {
        "name": "Up a Tree",
        "desc": ("You are about ten feet above the ground nestled among "
                 "some large branches. The nearest branch above you is "
                 "above your reach. On the branch beside you is a small "
                 "bird's nest."),
        "exits": {"d": "forest_path"},
        "items": ["nest"],
    },
    "forest_clearing": {
        "name": "Forest Clearing",
        "desc": ("You are in a clearing, with a forest surrounding you "
                 "on all sides. A path leads south. On the ground is a "
                 "pile of leaves. To the northeast a wisteria-wreathed "
                 "glass dome is just visible through the trees."),
        "exits": {"s": "forest_path", "e": "canyon_view",
                  "w": "north_of_house", "n": "forest_east",
                  "ne": "aviary"},
        "items": ["leaves"],
    },
    "forest_east": {
        "name": "Forest",
        "desc": ("This is a dimly lit forest of large trees. A clearing "
                 "is just visible to the east."),
        "exits": {"w": "behind_house", "e": "clearing_east", "s": "forest_clearing"},
        "items": [],
    },
    "clearing_east": {
        "name": "Clearing",
        "desc": ("You are in a small clearing on a well marked forest path "
                 "that extends to the east and west. A grating is set "
                 "into the ground."),
        "exits": {"w": "forest_east", "d": "grating_room", "e": "canyon_view"},
        "items": ["grating"],
        "needs": {"d": "key"},
    },
    "forest_south": {
        "name": "Forest",
        "desc": ("This is a forest, with trees in all directions around "
                 "you. To the east, sunlight glints between the trunks."),
        "exits": {"n": "forest_path", "e": "forest_path"},
        "items": [],
    },

    # Canyon / rainbow
    "canyon_view": {
        "name": "Canyon View",
        "desc": ("You are at the top of the Great Canyon on its west wall. "
                 "From here a spectacular view opens out across the canyon, "
                 "into the mighty Frigid River below. A rainbow crosses "
                 "over the falls to the east. To the north and west are "
                 "paths leading into the forest."),
        "exits": {"w": "forest_clearing", "n": "clearing_east", "d": "rocky_ledge"},
        "items": [],
    },
    "rocky_ledge": {
        "name": "Rocky Ledge",
        "desc": ("You are on a ledge about halfway up the wall of the "
                 "river canyon. You can see from here that the main flow "
                 "from Aragain Falls twists east. To the west the ledge "
                 "ends abruptly."),
        "exits": {"u": "canyon_view", "d": "canyon_bottom"},
        "items": [],
    },
    "canyon_bottom": {
        "name": "Canyon Bottom",
        "desc": ("You are beneath the walls of the river canyon, which may "
                 "be climbable here. To the north is a narrow path."),
        "exits": {"u": "rocky_ledge", "n": "end_of_rainbow"},
        "items": [],
    },
    "end_of_rainbow": {
        "name": "End of Rainbow",
        "desc": ("You are on a small, rocky beach on the continuation of "
                 "the Frigid River past the Falls. The beach is narrow due "
                 "to the presence of the river. The rainbow crosses over "
                 "you here, ending in a misty shimmer."),
        "exits": {"s": "canyon_bottom"},
        "items": [],
        # solid rainbow opens "u" to aragain_falls when rainbow_solid is True
    },

    # ---------------- Region 2: Cellar Branch ----------------
    "cellar": {
        "name": "Cellar",
        "desc": ("You are in a dark and damp cellar with a narrow "
                 "passageway leading north, and a crawlway to the south. "
                 "On the west is the bottom of a steep metal ramp which "
                 "is unclimbable."),
        "exits": {"u": "living_room", "n": "troll_room", "s": "east_of_chasm"},
        "items": [],
        "dark": True,
    },
    "east_of_chasm": {
        "name": "East of Chasm",
        "desc": ("You are on the east edge of a chasm, the bottom of which "
                 "cannot be seen. The east side is too steep for climbing. "
                 "Across the chasm to the west you can see a rough-hewn "
                 "doorway."),
        "exits": {"n": "cellar"},
        "items": [],
        "dark": True,
        # west to gallery if rainbow_solid? No — needs the boat or magic.
        # Simplified: stays a one-way reminder for the cyclops shortcut.
    },
    "troll_room": {
        "name": "The Troll Room",
        "desc": ("This is a small room with passages to the east and south "
                 "and a forbidding hole leading west. Bloodstains and deep "
                 "scratches (perhaps made by an axe) mar the walls."),
        "exits": {"s": "cellar", "e": "east_corridor", "w": "maze_1"},
        "items": [],
        "dark": True,
    },
    "east_corridor": {
        "name": "East-West Passage",
        "desc": ("This is a narrow east-west passageway. There is a "
                 "stairway leading down at the north end of the room."),
        "exits": {"w": "troll_room", "d": "round_room", "e": "round_room"},
        "items": [],
        "dark": True,
    },
    "round_room": {
        "name": "Round Room",
        "desc": ("This is a circular stone room with passages in many "
                 "directions. Several have been blocked by cave-ins. A "
                 "small twisting passage descends to the south."),
        "exits": {"u": "east_corridor", "se": "treasure_room",
                  "n": "narrow_passage", "sw": "loud_room",
                  "ne": "deep_canyon", "d": "twisting_passage"},
        "items": [],
        "dark": True,
    },
    "loud_room": {
        "name": "Loud Room",
        "desc": ("This is a large room with a ceiling which cannot be "
                 "seen from the floor. There is a deafening roar of "
                 "rushing water — you can barely hear yourself think. "
                 "On the floor lies a glint of metal."),
        "exits": {"ne": "round_room", "w": "damp_cave"},
        "items": ["platinum_bar"],
        "dark": True,
    },
    "damp_cave": {
        "name": "Damp Cave",
        "desc": ("This cave has exits to the east and west, and a low "
                 "passage continuing south. The walls drip with cold "
                 "moisture."),
        "exits": {"e": "loud_room", "w": "white_cliffs_n", "s": "reservoir_south"},
        "items": [],
        "dark": True,
    },
    "deep_canyon": {
        "name": "Deep Canyon",
        "desc": ("You are on the south edge of a deep canyon. Far below "
                 "you can hear the sound of rushing water. The path "
                 "narrows here and continues east."),
        "exits": {"sw": "round_room", "e": "dam"},
        "items": [],
        "dark": True,
    },
    "narrow_passage": {
        "name": "Narrow Passage",
        "desc": ("This is a long and narrow passage, bare of features. "
                 "It heads north and south."),
        "exits": {"s": "round_room", "n": "dome_room"},
        "items": [],
        "dark": True,
    },
    "dome_room": {
        "name": "Dome Room",
        "desc": ("You are at the periphery of a large dome, which forms "
                 "the ceiling of another room below. A wooden railing "
                 "circles the dome and protects you from a drop. A side "
                 "passage descends to a chamber thick with stalactites."),
        "exits": {"s": "narrow_passage", "d": "torch_room",
                  "e": "stalactite_room"},
        "items": [],
        "dark": True,
        "needs": {"d": "rope"},
    },
    "torch_room": {
        "name": "Torch Room",
        "desc": ("This is a large room with a prominent doorway leading "
                 "down a staircase. Above you is the large dome. Sitting "
                 "in the middle of the room is a white ivory torch, "
                 "giving off a strange light. A passage leads west."),
        "exits": {"u": "dome_room", "d": "temple", "w": "mine_entrance"},
        "items": ["torch"],
    },
    "treasure_room": {
        "name": "Treasure Room",
        "desc": ("This is a large room, whose east wall is solid granite. "
                 "A number of discarded bags, which crumble at your touch, "
                 "lie scattered about."),
        "exits": {"nw": "round_room"},
        "items": ["coins", "silver_chalice"],
        "dark": True,
    },

    # ---------------- Region 3: Maze ----------------
    "maze_1": {
        "name": "Maze",
        "desc": "You are in a maze of twisty little passages, all alike.",
        "exits": {"n": "maze_2", "e": "troll_room", "s": "maze_1", "w": "maze_4"},
        "items": [],
        "dark": True,
    },
    "maze_2": {
        "name": "Maze",
        "desc": "You are in a maze of twisty little passages, all alike.",
        "exits": {"w": "maze_1", "s": "maze_3", "n": "dead_end_a"},
        "items": [],
        "dark": True,
    },
    "maze_3": {
        "name": "Maze",
        "desc": "You are in a maze of twisty little passages, all alike.",
        "exits": {"e": "maze_4", "u": "maze_2", "d": "maze_5"},
        "items": ["skeleton"],
        "dark": True,
    },
    "maze_4": {
        "name": "Maze",
        "desc": ("You are in a maze of twisty little passages, all alike. "
                 "One passage gleams oddly to the west."),
        "exits": {"w": "glass_maze", "n": "maze_1", "e": "grating_room",
                  "sw": "maze_3"},
        "items": [],
        "dark": True,
    },
    "maze_5": {
        "name": "Maze",
        "desc": "You are in a maze of twisty little passages, all alike.",
        "exits": {"u": "maze_3", "s": "cyclops_room", "ne": "maze_6"},
        "items": [],
        "dark": True,
    },
    "maze_6": {
        "name": "Maze",
        "desc": "You are in a maze of twisty little passages, all alike.",
        "exits": {"sw": "maze_5", "u": "maze_7", "e": "maze_4"},
        "items": ["granola_bar"],
        "dark": True,
    },
    "maze_7": {
        "name": "Maze",
        "desc": "You are in a maze of twisty little passages, all alike.",
        "exits": {"d": "maze_6", "n": "dead_end_c"},
        "items": [],
        "dark": True,
    },
    "dead_end_c": {
        "name": "Dead End",
        "desc": ("This is the back of the cave. You can faintly hear "
                 "growling in the distance."),
        "exits": {"s": "maze_7"},
        "items": ["hellhound_warning"],
        "dark": True,
    },
    "dead_end_a": {
        "name": "Dead End",
        "desc": ("You have come to a dead end in the maze. A faint draft "
                 "seems to come from the south."),
        "exits": {"s": "maze_2"},
        "items": ["scroll"],
        "dark": True,
    },
    "grating_room": {
        "name": "Grating Room",
        "desc": ("You are in a small room near the maze. Above you is a "
                 "grating set into the rock."),
        "exits": {"u": "clearing_east", "w": "maze_4"},
        "items": [],
        "dark": True,
    },

    # ---------------- Region 4: Cyclops / Studio ----------------
    "cyclops_room": {
        "name": "Cyclops Room",
        "desc": ("This room has an exit to the northwest and a staircase "
                 "leading up. A wooden door, somewhat rotted, is set in "
                 "the western wall. Stained light filters down from "
                 "above."),
        "exits": {"nw": "maze_5", "u": "treasure_room_upstairs"},
        "items": [],
    },
    "treasure_room_upstairs": {
        "name": "Strange Passage",
        "desc": ("This is a long passage with a door at its eastern "
                 "end. The thief's hideout lies further north."),
        "exits": {"d": "cyclops_room", "n": "thief_hideout"},
        "items": [],
    },
    "thief_hideout": {
        "name": "Treasure Room (Thief's Hideout)",
        "desc": ("This is a small chamber where the thief has stashed "
                 "his ill-gotten gains. Tapestries cover the walls and "
                 "torches cast a flickering light."),
        "exits": {"s": "treasure_room_upstairs", "u": "gallery"},
        "items": [],
    },
    "gallery": {
        "name": "Gallery",
        "desc": ("This is an art gallery. Most of the paintings have "
                 "been stolen by vandals with exceptional taste. A "
                 "stairway leads up. Light streams through skylights."),
        "exits": {"d": "thief_hideout", "u": "studio"},
        "items": ["painting"],
    },
    "studio": {
        "name": "Studio",
        "desc": ("This appears to have been an artist's studio. There are "
                 "wild and undisciplined paintings on the walls, and "
                 "easels with palettes and brushes. A small chimney leads "
                 "up. A passage leads down."),
        "exits": {"d": "gallery", "u": "kitchen"},
        "items": ["sapphire_bracelet"],
    },

    # ---------------- Region 5: Coal Mine ----------------
    "mine_entrance": {
        "name": "Mine Entrance",
        "desc": ("You are standing at the entrance of what might have been "
                 "a coal mine. The shaft enters the west wall and leads "
                 "down. There are rails for ore-carts here."),
        "exits": {"e": "torch_room", "w": "squeaky_room"},
        "items": [],
    },
    "squeaky_room": {
        "name": "Squeaky Room",
        "desc": ("You are in a small room. Strange squeaky sounds may be "
                 "heard coming from the passage at the north end. You may "
                 "also escape to the east."),
        "exits": {"e": "mine_entrance", "n": "bat_room"},
        "items": [],
        "dark": True,
    },
    "bat_room": {
        "name": "Bat Room",
        "desc": ("You are in a small room which has doors only to the "
                 "east and south. A large vampire bat hangs from the ceiling."),
        "exits": {"s": "squeaky_room", "e": "shaft_room"},
        "items": ["jade_figurine"],
        "dark": True,
        # bat carries you to a random place unless you carry garlic
    },
    "shaft_room": {
        "name": "Shaft Room",
        "desc": ("This is a large room, in the middle of which is a small "
                 "shaft descending through the floor into darkness below. "
                 "To the west and north are exits from this room. A small "
                 "basket is attached to a winch."),
        "exits": {"w": "bat_room", "n": "smelly_room", "d": "drafty_room"},
        "items": ["basket"],
        "dark": True,
    },
    "smelly_room": {
        "name": "Smelly Room",
        "desc": ("This is a small non-descript room. The smell of "
                 "decaying organic matter is overpowering. A staircase "
                 "leads down."),
        "exits": {"s": "shaft_room", "d": "coal_mine_1"},
        "items": [],
        "dark": True,
    },
    "coal_mine_1": {
        "name": "Coal Mine",
        "desc": "You are in a non-descript part of a coal mine.",
        "exits": {"u": "smelly_room", "n": "coal_mine_2", "ne": "coal_mine_2"},
        "items": [],
        "dark": True,
    },
    "coal_mine_2": {
        "name": "Coal Mine",
        "desc": "You are in a non-descript part of a coal mine.",
        "exits": {"s": "coal_mine_1", "se": "coal_mine_1", "sw": "ladder_top"},
        "items": [],
        "dark": True,
    },
    "ladder_top": {
        "name": "Ladder Top",
        "desc": ("This is a very small room. In the corner is a rickety "
                 "wooden ladder, leading downward. It might be safe to "
                 "descend, but you'd have to leave the ladder behind to "
                 "go up."),
        "exits": {"d": "ladder_bottom", "e": "coal_mine_2"},
        "items": [],
        "dark": True,
    },
    "ladder_bottom": {
        "name": "Ladder Bottom",
        "desc": ("This is a rather wide room. On one side is the bottom "
                 "of a narrow wooden ladder. To the west and the south "
                 "are passages leaving the room."),
        "exits": {"u": "ladder_top", "w": "machine_room", "s": "dead_end_b"},
        "items": [],
        "dark": True,
    },
    "dead_end_b": {
        "name": "Dead End",
        "desc": ("You have come to a dead end. In the corner is a small "
                 "lump of coal."),
        "exits": {"n": "ladder_bottom"},
        "items": ["coal"],
        "dark": True,
    },
    "machine_room": {
        "name": "Machine Room",
        "desc": ("This is a large, cold room whose sole exit is to the "
                 "east. In one corner there is a machine which is "
                 "labelled 'Frobozz Magic Compression Co'. The "
                 "machine has a large lid which is closed, and a "
                 "switch on the side."),
        "exits": {"e": "ladder_bottom"},
        "items": ["machine"],
        "dark": True,
    },
    "drafty_room": {
        "name": "Drafty Room",
        "desc": ("This is a small drafty room in which is the bottom of "
                 "a long shaft. To the south is a passageway. A small "
                 "basket dangles from a winch above."),
        "exits": {"u": "shaft_room", "s": "slide_room"},
        "items": [],
        "dark": True,
    },
    "slide_room": {
        "name": "Slide Room",
        "desc": ("This is a small chamber, which appears to have been "
                 "part of a coal mine. On the south wall of the chamber "
                 "the letters 'Granite Wall' are etched in the rock. To "
                 "the east is a long slide which empties into darkness. "
                 "A small fissure in the rock leads down into a red glow."),
        "exits": {"n": "drafty_room", "e": "cellar",
                  "d": "lava_room"},
        "items": [],
        "dark": True,
    },

    # ---------------- Region 6: River / Dam / Reservoir ----------------
    "dam": {
        "name": "Dam",
        "desc": ("You are standing on the top of the Flood Control Dam #3, "
                 "which was quite a tourist attraction in times far "
                 "distant. There are paths to the north, south, and west. "
                 "There is a control panel here, on which a large metal "
                 "bolt is mounted. Next to the bolt is a small green plastic "
                 "bubble surrounding a yellow button."),
        "exits": {"w": "deep_canyon", "n": "dam_lobby",
                  "s": "dam_base"},
        "items": ["yellow_button"],
    },
    "dam_lobby": {
        "name": "Dam Lobby",
        "desc": ("This room appears to have been the waiting room for "
                 "groups touring the dam. There are exits here to the "
                 "north and east. A sign on the wall reads: 'All visitors "
                 "must check in at the Maintenance Room.'"),
        "exits": {"s": "dam", "n": "maintenance_room"},
        "items": [],
    },
    "maintenance_room": {
        "name": "Maintenance Room",
        "desc": ("This is what appears to have been the maintenance room "
                 "for Flood Control Dam #3. Various switches and tools, "
                 "such as might be used by an operator, are mounted on "
                 "the walls. A blue button is mounted in a panel near "
                 "the doorway."),
        "exits": {"s": "dam_lobby"},
        "items": ["wrench", "screwdriver", "deflated_boat", "pump",
                  "matchbook", "blue_button"],
    },
    "dam_base": {
        "name": "Dam Base",
        "desc": ("You are at the base of Flood Control Dam #3, which "
                 "looms above you. The river roars past on its way "
                 "downstream. The dam may be climbed."),
        "exits": {"u": "dam", "n": "frigid_river_1"},
        "items": [],
    },

    "stream_view": {
        "name": "Stream View",
        "desc": ("You are standing on a path beside a gently flowing "
                 "stream. The path follows the stream, which flows from "
                 "east to west."),
        "exits": {"e": "reservoir_south", "w": "white_cliffs_n"},
        "items": [],
    },

    "reservoir_south": {
        "name": "Reservoir South",
        "desc": ("You are at the south end of a large reservoir. To "
                 "the north, across the water, you can see a beach. A "
                 "passage leads north into the water — when it is drained, "
                 "the reservoir floor may be crossed on foot."),
        "exits": {"w": "stream_view", "n": "reservoir", "e": "damp_cave"},
        "items": [],
        # n only passable when reservoir_drained
    },
    "reservoir": {
        "name": "Reservoir",
        "desc": ("You are on what used to be a large reservoir, but which "
                 "is now a large mud pit, with little water left. The mud "
                 "is treacherous, and there is a faint smell of decay. "
                 "Embedded in the mud are several artefacts."),
        "exits": {"s": "reservoir_south", "n": "reservoir_north"},
        "items": ["trunk_of_jewels"],
        "needs_state": "reservoir_drained",
    },
    "reservoir_north": {
        "name": "Reservoir North",
        "desc": ("You are in a long room, to the north of which was once "
                 "a reservoir. The mud-floor of the reservoir is exposed "
                 "to the south. A stream of water flows from out of a "
                 "small hole in the wall."),
        "exits": {"s": "reservoir", "n": "stream"},
        "items": [],
    },
    "stream": {
        "name": "Stream",
        "desc": ("You are on the gently flowing stream. The upstream "
                 "side is too steep to climb. A large sluice gate empties "
                 "into the stream from the south."),
        "exits": {"s": "reservoir_north"},
        "items": [],
    },

    "white_cliffs_n": {
        "name": "White Cliffs Beach (North)",
        "desc": ("You are on a narrow strip of beach which runs along "
                 "the base of the cliffs. There is a sheer drop to the "
                 "east into the swiftly flowing river."),
        "exits": {"s": "white_cliffs_s", "e": "stream_view"},
        "items": [],
    },
    "white_cliffs_s": {
        "name": "White Cliffs Beach (South)",
        "desc": ("You are on a rocky, narrow strip of beach beside the "
                 "Cliffs. A frigid river flows past, swift and merciless."),
        "exits": {"n": "white_cliffs_n"},
        "items": [],
    },

    "frigid_river_1": {
        "name": "Frigid River",
        "desc": ("You are on the Frigid River in the vicinity of the Dam. "
                 "The river flows quietly here. There is a landing on the "
                 "western shore."),
        "exits": {"s": "frigid_river_2", "w": "dam_base"},
        "items": [],
        "river": True,
    },
    "frigid_river_2": {
        "name": "Frigid River",
        "desc": ("The river turns a corner here making it impossible to "
                 "see the Dam. The White Cliffs loom on the east shore "
                 "and large rocks prevent landing on the west."),
        "exits": {"s": "frigid_river_3", "e": "white_cliffs_n"},
        "items": [],
        "river": True,
    },
    "frigid_river_3": {
        "name": "Frigid River",
        "desc": ("The river is wider here, and slower. A red buoy bobs "
                 "in the middle of the channel. To the east is Sandy Beach."),
        "exits": {"s": "aragain_falls", "e": "sandy_beach"},
        "items": ["buoy"],
        "river": True,
    },
    "sandy_beach": {
        "name": "Sandy Beach",
        "desc": ("You are on a large sandy beach on the east shore of "
                 "the river, which is flowing quickly by. A path runs "
                 "beside the river to the north, and a passage is cut "
                 "into the cliff to the east."),
        "exits": {"w": "frigid_river_3", "n": "frigid_river_2"},
        "items": ["shovel"],
    },
    "aragain_falls": {
        "name": "Aragain Falls",
        "desc": ("You are at the top of Aragain Falls, an enormous "
                 "waterfall with a drop of about 450 feet. The only safe "
                 "way down is east, along the rainbow."),
        "exits": {"n": "frigid_river_3"},
        "items": [],
        # 'e' to end_of_rainbow only when rainbow_solid
    },

    # ---------------- Region 7: Temple / Hades ----------------
    "temple": {
        "name": "Temple",
        "desc": ("This is the north end of a large temple. On the east "
                 "wall is an ancient inscription, probably a prayer in a "
                 "long-forgotten language. An eerie passage leads east "
                 "from the temple."),
        "exits": {"u": "torch_room", "s": "altar", "e": "egyptian_room"},
        "items": ["brass_bell"],
        "dark": True,
    },
    "egyptian_room": {
        "name": "Egyptian Room",
        "desc": ("This is a room which looks like an Egyptian tomb. There "
                 "is an ascending staircase to the west, and an exit east. "
                 "In the centre is a gold coffin."),
        "exits": {"w": "temple"},
        "items": ["gold_coffin"],
        "dark": True,
    },
    "altar": {
        "name": "Altar",
        "desc": ("This is the south end of a large temple. In front of "
                 "you is what appears to be an altar. In one corner is a "
                 "small hole in the floor which leads into darkness. You "
                 "probably could not get back up it."),
        "exits": {"n": "temple", "d": "cave_below"},
        "items": ["candles", "black_book"],
        "dark": True,
    },
    "cave_below": {
        "name": "Cave",
        "desc": ("This is a tiny cave with entrances west and north, "
                 "and a dark, forbidding staircase leading down. A "
                 "draught issues from a small crack to the east."),
        "exits": {"n": "altar", "d": "entrance_to_hades", "e": "damp_passage"},
        "items": [],
        "dark": True,
    },
    "entrance_to_hades": {
        "name": "Entrance to Hades",
        "desc": ("You are outside a large gateway, on which is inscribed: "
                 "    Abandon every hope all ye who enter here.\n"
                 "The gate is open; through it you can see a desolation, "
                 "with a pile of mangled bodies in one corner. Thousands "
                 "of voices, lamenting some hideous fate, can be heard."),
        "exits": {"u": "cave_below", "s": "land_of_dead"},
        "items": [],
        "dark": True,
    },
    "land_of_dead": {
        "name": "Land of the Living Dead",
        "desc": ("You have entered the Land of the Living Dead. Thousands "
                 "of lost souls can be heard wailing here. In one corner "
                 "lies a moaning spirit."),
        "exits": {"n": "entrance_to_hades"},
        "items": ["crystal_skull"],
        "dark": True,
        # passage requires bell+book+candles ritual
    },

    # =================================================================
    #  REGION 8: ZORK II — Wizard's domain, Carousel, Tea Room, Menhir
    # =================================================================
    "twisting_passage": {
        "name": "Twisting Passage",
        "desc": ("This is a long, twisting passage in the rock, with a "
                 "low ceiling. It winds downward into the gloom."),
        "exits": {"u": "round_room", "d": "carousel_room"},
        "items": [],
        "dark": True,
    },
    "carousel_room": {
        "name": "Carousel Room",
        "desc": ("This is a circular room with eight identical exits, "
                 "one in each direction. A faint humming sound fills the "
                 "air. As you stand still, the room itself seems to "
                 "rotate around you."),
        "exits": {"n": "wizards_workshop", "ne": "tea_room",
                  "e": "menhir_room", "se": "riddle_room",
                  "s": "pearl_room", "sw": "marble_hallway",
                  "w": "topiary_maze", "nw": "robot_room",
                  "u": "twisting_passage"},
        "items": [],
        "dark": True,
        "carousel": True,
    },

    "wizards_workshop": {
        "name": "Wizard's Workshop",
        "desc": ("This appears to be the laboratory of the legendary "
                 "Wizard of Frobozz. Glass beakers bubble on iron stands, "
                 "and a tattered spellbook lies on a podium. Above it "
                 "hangs a banner: 'Six F's of Magic.'"),
        "exits": {"s": "carousel_room", "n": "cliff_path"},
        "items": ["spellbook", "wand"],
    },
    "cliff_path": {
        "name": "Cliff Path",
        "desc": ("This is a steep cliff path leading up to a high "
                 "ledge. The roar of a distant volcano can be heard far "
                 "below."),
        "exits": {"s": "wizards_workshop", "u": "ledge_above",
                  "d": "volcano_bottom"},
        "items": [],
    },
    "ledge_above": {
        "name": "High Ledge",
        "desc": ("You are on a high ledge overlooking a vast lava-filled "
                 "crater. The heat is intense. A wire-mesh receptacle "
                 "sits here, perhaps part of some flying contraption."),
        "exits": {"d": "cliff_path"},
        "items": ["t_shirt"],
    },

    "tea_room": {
        "name": "Tea Room",
        "desc": ("This is a small room, decorated like an English "
                 "tea-room. A wooden table holds four small glass "
                 "bottles, each labelled in a different colour: BLUE, "
                 "RED, GREEN, and ORANGE. Beside them is a plate with "
                 "four pieces of cake, similarly coloured."),
        "exits": {"sw": "carousel_room"},
        "items": ["cake_blue", "cake_red", "cake_green", "cake_orange",
                  "bottle_blue", "bottle_red", "bottle_green",
                  "bottle_orange"],
    },

    "menhir_room": {
        "name": "Menhir Room",
        "desc": ("This is a large room, in the centre of which is a huge "
                 "stone menhir, easily ten feet tall. Crude runes are "
                 "carved upon it. Exits leave to the west, east, and a "
                 "hole leads down."),
        "exits": {"w": "carousel_room", "e": "garden", "d": "crypt"},
        "items": ["menhir"],
    },
    "garden": {
        "name": "Walled Garden",
        "desc": ("You are in a walled garden of indescribable beauty. "
                 "Flowering plants of every colour line the paths. A "
                 "small pool reflects the canopy above. A wrought-iron "
                 "gate leads west."),
        "exits": {"w": "menhir_room", "n": "pool_room", "s": "library"},
        "items": [],
    },
    "pool_room": {
        "name": "Pool Room",
        "desc": ("This is a small grotto containing a clear, calm pool. "
                 "Coins glint dully from the bottom."),
        "exits": {"s": "garden"},
        "items": ["zorkmid"],
    },
    "library": {
        "name": "Library",
        "desc": ("This is a dusty library, lined with shelves of "
                 "leather-bound volumes. Most are worthless, but one "
                 "appears to be a rare first edition."),
        "exits": {"n": "garden"},
        "items": ["rare_book"],
    },
    "crypt": {
        "name": "Crypt",
        "desc": ("This is a stone crypt, the resting place of some "
                 "long-dead lord. A heavy stone sarcophagus is set in "
                 "the centre. A passage leads up."),
        "exits": {"u": "menhir_room"},
        "items": ["sarcophagus"],
    },

    "riddle_room": {
        "name": "Riddle Room",
        "desc": ("This is a featureless room save for a stone face set "
                 "in the eastern wall. As you enter, the face intones a "
                 "riddle: 'What walks on four legs in the morning, two "
                 "at noon, and three in the evening?' (SAY MAN to "
                 "answer.) The west exit returns to the carousel."),
        "exits": {"nw": "carousel_room"},
        "items": [],
        # east exit appears after answering "man"
    },
    "pearl_room": {
        "name": "Pearl Room",
        "desc": ("This is a small bright room, oddly tropical, with "
                 "white sand on the floor. In the centre lies a huge "
                 "closed oyster. Sounds of distant carnival music drift "
                 "in from somewhere."),
        "exits": {"n": "carousel_room"},
        "items": ["oyster"],
    },
    "marble_hallway": {
        "name": "Marble Hallway",
        "desc": ("This is a long marble hallway, polished to a high "
                 "sheen. A massive vault door looms to the west, "
                 "labelled 'BANK OF ZORK.' The hallway returns north to "
                 "the carousel."),
        "exits": {"ne": "carousel_room", "w": "bank_entrance"},
        "items": [],
    },
    "topiary_maze": {
        "name": "Topiary Maze",
        "desc": ("You are in a small maze of carefully clipped hedges "
                 "shaped like animals. The lions and griffins watch with "
                 "blank topiary eyes. Paths twist in several directions."),
        "exits": {"e": "carousel_room", "n": "topiary_2", "s": "topiary_3"},
        "items": [],
    },
    "topiary_2": {
        "name": "Topiary Maze",
        "desc": "You are in a small maze of carefully clipped hedges.",
        "exits": {"s": "topiary_maze", "e": "topiary_3", "w": "dragon_lair"},
        "items": [],
    },
    "topiary_3": {
        "name": "Topiary Maze",
        "desc": "You are in a small maze of carefully clipped hedges.",
        "exits": {"n": "topiary_maze", "w": "topiary_2", "e": "princess_room"},
        "items": [],
    },
    "princess_room": {
        "name": "Princess's Bower",
        "desc": ("This is a tiny clearing within the maze. A princess "
                 "sits weeping on a stone bench, watched over by a "
                 "skittish unicorn. The unicorn wears a jewelled collar."),
        "exits": {"w": "topiary_3"},
        "items": ["princess", "unicorn"],
    },
    "robot_room": {
        "name": "Machine Hall",
        "desc": ("This is a large, well-lit hall. In one corner stands "
                 "an enormous mechanical robot, dormant but humming "
                 "faintly. A control panel is set in its chest."),
        "exits": {"se": "carousel_room", "e": "oddly_1"},
        "items": ["robot"],
    },

    # Oddly-angled rooms (tesseract): four rooms wrapping non-Euclidean
    "oddly_1": {
        "name": "Oddly-Angled Room",
        "desc": ("This is a peculiar room whose walls meet at impossible "
                 "angles. Your sense of direction is utterly confused."),
        "exits": {"n": "oddly_2", "e": "oddly_3", "s": "oddly_4",
                  "w": "robot_room", "u": "oddly_3"},
        "items": [],
    },
    "oddly_2": {
        "name": "Oddly-Angled Room",
        "desc": ("This is a peculiar room whose walls meet at impossible "
                 "angles. The floor seems to be the ceiling."),
        "exits": {"n": "oddly_4", "s": "oddly_1", "e": "oddly_1",
                  "w": "oddly_3"},
        "items": ["crystal_sphere"],
    },
    "oddly_3": {
        "name": "Oddly-Angled Room",
        "desc": ("This is a peculiar room whose walls meet at impossible "
                 "angles. Gravity seems negotiable."),
        "exits": {"d": "oddly_4", "u": "oddly_2", "e": "oddly_2",
                  "w": "oddly_1"},
        "items": [],
    },
    "oddly_4": {
        "name": "Oddly-Angled Room",
        "desc": ("This is a peculiar room whose walls meet at impossible "
                 "angles. You suspect you are inside a tesseract."),
        "exits": {"u": "oddly_3", "s": "oddly_2", "n": "oddly_1"},
        "items": [],
    },

    # Bank of Zork
    "bank_entrance": {
        "name": "Bank of Zork — Lobby",
        "desc": ("This is the spacious lobby of the Bank of Zork. A "
                 "marble counter runs along one wall. Two shimmering "
                 "curtains of light occupy the northern and western "
                 "walls. A small bronze plaque is mounted by the "
                 "lobby door."),
        "exits": {"e": "marble_hallway", "n": "depository",
                  "w": "viewing_room"},
        "items": ["bank_plaque"],
    },
    "depository": {
        "name": "Depository",
        "desc": ("This is the inner vault of the Bank of Zork. Stacks "
                 "of bills line the walls, and a portrait of J. Pierpoint "
                 "Flathead hangs above a small safe. The vault has two "
                 "exits — south, back through the curtain you came in "
                 "by, and east, through a second curtain of light."),
        "exits": {"s": "bank_entrance", "e": "bank_entrance"},
        "items": ["bills", "portrait"],
        "bank_vault": True,
    },
    "viewing_room": {
        "name": "Viewing Room",
        "desc": ("This is a small observation room. Through a curtain "
                 "of light you can see the bank lobby clearly. Engraved "
                 "above the curtain in tiny letters: 'OUT THE WAY YOU "
                 "CAME, EMPTY-HANDED ONLY.'"),
        "exits": {"e": "bank_entrance"},
        "items": [],
    },
    "chairman_office": {
        "name": "Chairman's Office",
        "desc": ("This is a small, plush office with no obvious doors. "
                 "A small brass plaque on the wall reads: 'FOR YOUR "
                 "CONVENIENCE, PERSONS CARRYING BANK PROPERTY ARE "
                 "DEPOSITED IN THIS ROOM. To leave, surrender the "
                 "property and a curtain of light will reappear.'"),
        "exits": {},   # appears once treasures dropped
        "items": [],
        "bank_trap": True,
    },

    # Dragon / Ice
    "dragon_lair": {
        "name": "Dragon's Lair",
        "desc": ("This is the lair of an enormous red dragon, who eyes "
                 "you with hungry interest. Smoke curls from his nostrils. "
                 "An opening leads west to a colder passage."),
        "exits": {"e": "topiary_2", "w": "ice_room"},
        "items": ["dragon"],
    },
    "ice_room": {
        "name": "Ice Room",
        "desc": ("This is a freezing chamber walled with sheer blue ice. "
                 "A small lake of ice covers the floor. Your breath "
                 "fogs the air."),
        "exits": {"e": "dragon_lair"},
        "items": [],
    },

    # Volcano
    "volcano_bottom": {
        "name": "Volcano Bottom",
        "desc": ("You are at the bottom of an enormous extinct volcano. "
                 "The volcano walls rise up around you, lit dimly by an "
                 "orange glow from somewhere below. An odd contraption "
                 "of cloth, wire, and a wicker receptacle sits here — "
                 "evidently a balloon."),
        "exits": {"u": "cliff_path"},
        "items": ["deflated_balloon", "braided_wire"],
    },
    "volcano_air_1": {
        "name": "Volcano (Low Altitude)",
        "desc": ("You are airborne in the volcano shaft, the balloon "
                 "drifting slowly upwards. A ledge is visible to the east."),
        "exits": {"e": "ledge_low"},
        "items": [],
        "balloon_zone": True,
    },
    "volcano_air_2": {
        "name": "Volcano (Mid Altitude)",
        "desc": ("You are higher in the volcano shaft. Ledges are "
                 "visible to the east and the west."),
        "exits": {"e": "ledge_mid", "w": "ledge_mid_w"},
        "items": [],
        "balloon_zone": True,
    },
    "volcano_air_3": {
        "name": "Volcano (High Altitude)",
        "desc": ("You are near the top of the volcano shaft. A ledge is "
                 "visible to the east. The rim is just above you."),
        "exits": {"e": "ledge_high", "u": "volcano_top"},
        "items": [],
        "balloon_zone": True,
    },
    "volcano_top": {
        "name": "Volcano Rim",
        "desc": ("You are at the rim of the volcano. The view is "
                 "magnificent — far in the distance you can see the "
                 "white house and the forest. The wind threatens to "
                 "blow the balloon over."),
        "exits": {"d": "volcano_air_3"},
        "items": [],
        "balloon_zone": True,
    },
    "ledge_low": {
        "name": "Volcano Ledge (Low)",
        "desc": ("This is a narrow ledge on the volcano wall. A small "
                 "carved figure rests here."),
        "exits": {},  # only reachable/leavable via balloon
        "items": ["figurine_volcano"],
    },
    "ledge_mid": {
        "name": "Volcano Ledge (Middle East)",
        "desc": ("This is a wider ledge with the bleached remains of a "
                 "previous adventurer. Among the bones is a bronze "
                 "amulet."),
        "exits": {},
        "items": ["bronze_amulet"],
    },
    "ledge_mid_w": {
        "name": "Volcano Ledge (Middle West)",
        "desc": ("A narrow ledge with the carcass of a bird. In its claws "
                 "is a folded slip of paper."),
        "exits": {},
        "items": ["paper_note"],
    },
    "ledge_high": {
        "name": "Volcano Ledge (High)",
        "desc": ("This is the highest ledge. A magnificent platinum "
                 "feather rests here, gleaming in the firelight."),
        "exits": {},
        "items": ["platinum_feather"],
    },

    # =================================================================
    #  REGION 9: ZORK III — Underground Empire's depths
    # =================================================================
    "damp_passage": {
        "name": "Damp Passage",
        "desc": ("This is a narrow, dripping passage, slick with moisture. "
                 "It leads east into darkness."),
        "exits": {"w": "cave_below", "e": "junction"},
        "items": [],
        "dark": True,
    },
    "junction": {
        "name": "Junction",
        "desc": ("This is a wide chamber where many passages converge. "
                 "Tunnels lead in every cardinal direction. A wooden "
                 "signpost stands lopsided in the centre."),
        "exits": {"w": "damp_passage", "n": "cliff", "e": "aqueduct",
                  "s": "engravings_cave", "ne": "mirror_room_e",
                  "nw": "land_of_shadow", "se": "indecorous_room",
                  "sw": "royal_puzzle", "u": "rotunda"},
        "items": ["signpost"],
        "dark": True,
    },
    "land_of_shadow": {
        "name": "Land of Shadow",
        "desc": ("This is a featureless grey realm, formless and "
                 "lightless. A hooded figure, your equal in every "
                 "respect, faces you across the void. He carries a "
                 "weapon and seems ready to fight."),
        "exits": {"se": "junction"},
        "items": ["hooded_figure"],
        "dark": False,
    },
    "mirror_room_e": {
        "name": "Mirror Room (East)",
        "desc": ("This is a small room with mirror-bright walls. In the "
                 "centre, a free-standing mirror reflects you "
                 "perfectly. Through it you glimpse another room."),
        "exits": {"sw": "junction"},
        "items": ["mirror"],
    },
    "mirror_room_w": {
        "name": "Mirror Room (West)",
        "desc": ("This is the twin of the eastern mirror room. The "
                 "free-standing mirror here glints with the same "
                 "uncanny depth."),
        "exits": {"e": "vestibule"},
        "items": [],
    },
    "vestibule": {
        "name": "Royal Vestibule",
        "desc": ("This is a richly appointed antechamber. Threadbare "
                 "tapestries depict scenes of the Flathead dynasty. A "
                 "great door leads east."),
        "exits": {"w": "mirror_room_w", "e": "throne_room"},
        "items": [],
    },
    "throne_room": {
        "name": "Throne Room",
        "desc": ("This is the throne room of the Lord of Zork. A massive "
                 "stone throne dominates the chamber. On its arm rests "
                 "a heavy iron crown."),
        "exits": {"w": "vestibule", "u": "parapet"},
        "items": ["iron_crown"],
    },
    "parapet": {
        "name": "Parapet",
        "desc": ("You stand upon a high parapet. Below you lies the "
                 "Royal Garden of the lost kings. The wind is fierce."),
        "exits": {"d": "throne_room"},
        "items": [],
    },
    "cliff": {
        "name": "Cliff",
        "desc": ("You are on the side of a precipice, clinging to a "
                 "narrow ledge. Far above, a small ledge offers escape; "
                 "far below, a beach lies along the underground sea. "
                 "There is a man hanging from a frayed rope just out "
                 "of reach above you."),
        "exits": {"s": "junction", "d": "beach_z3"},
        "items": ["hanging_man"],
        "time_travel": True,
    },
    "cliff_top": {
        "name": "Cliff Top",
        "desc": ("You stand on a high cliff overlooking an underground "
                 "sea. The frayed rope dangles down into the void. From "
                 "here, you could lower it further if you had a "
                 "purpose."),
        "exits": {"d": "cliff"},
        "items": [],
    },
    "beach_z3": {
        "name": "Underground Beach",
        "desc": ("This is a pale sand beach beside an enormous underground "
                 "sea. The water laps quietly at your feet. A small chest "
                 "lies half-buried in the sand."),
        "exits": {"u": "cliff", "n": "aqueduct"},
        "items": ["chest_z3"],
    },
    "aqueduct": {
        "name": "Aqueduct",
        "desc": ("This is a long stone aqueduct, half-filled with cold "
                 "water. The current flows from the south."),
        "exits": {"s": "beach_z3", "w": "junction", "n": "tomb_flatheads"},
        "items": [],
    },
    "tomb_flatheads": {
        "name": "Tomb of the Twelve Flatheads",
        "desc": ("This is the final resting place of the twelve Flatheads "
                 "of Quendor. Twelve carved sarcophagi line the walls, "
                 "each crowned with a name plaque. In the centre of the "
                 "room stands a single, ornate object — the Amulet of "
                 "Zork."),
        "exits": {"s": "aqueduct"},
        "items": ["amulet_of_zork"],
    },
    "engravings_cave": {
        "name": "Engravings Cave",
        "desc": ("The walls of this cave are covered in ancient "
                 "engravings, retelling the legends of the Great "
                 "Underground Empire. One inscription reads:\n"
                 "    'Who masters all four trials — Mirror, Shadow, "
                 "Time, and Puzzle — shall be raised to the Master of "
                 "the Dungeon.'"),
        "exits": {"n": "junction"},
        "items": [],
    },
    "indecorous_room": {
        "name": "Indecorous Room",
        "desc": ("This is a damp, fungus-laden chamber. A drowning "
                 "woman thrashes in a deep pool in the centre, "
                 "desperately calling for help."),
        "exits": {"nw": "junction"},
        "items": ["drowning_woman"],
    },
    "royal_puzzle": {
        "name": "Royal Puzzle",
        "desc": ("This is a square chamber whose floor is divided into "
                 "sixteen square stone blocks. Some can be slid. A "
                 "doorway lies somewhere in this configuration, but not "
                 "always in the same place. (Try PUSH BLOCK N/S/E/W.)"),
        "exits": {"ne": "junction"},
        "items": [],
        "royal_puzzle": True,
    },
    "dungeon_masters_lair": {
        "name": "Dungeon Master's Lair",
        "desc": ("This is the abode of the legendary Dungeon Master. He "
                 "watches you with calm, ageless eyes. 'You have "
                 "completed the four trials. The Endgame lies beyond.'"),
        "exits": {"e": "endgame_entrance"},
        "items": ["dungeon_master"],
    },
    # =================================================================
    #  REGION 11: Mainframe-only / cut-content rooms
    # =================================================================
    "aviary": {
        "name": "Aviary",
        "desc": ("This is a high-ceilinged glass aviary, filled with the "
                 "song of countless birds. A great wisteria climbs the "
                 "central column. On a cushion of moss in the corner "
                 "rests a small woven basket — the songbird's nest."),
        "exits": {"sw": "forest_clearing"},
        "items": ["songbirds_nest"],
    },
    "lava_room": {
        "name": "Lava Room",
        "desc": ("This is a small grotto whose floor is split by a "
                 "channel of slow-moving lava. The heat is intense. A "
                 "small gnome, oddly cheerful, stands beside the channel "
                 "warming his hands. He looks up as you enter."),
        "exits": {"u": "slide_room"},
        "items": ["gnome"],
    },
    "glass_maze": {
        "name": "Glass Maze",
        "desc": ("You are in a small maze whose walls are sheets of "
                 "polished glass, so clean you sometimes mistake "
                 "passages for solid walls. Reflections multiply your "
                 "image dizzyingly."),
        "exits": {"e": "maze_4", "n": "glass_maze_2", "s": "glass_maze_3"},
        "items": [],
    },
    "glass_maze_2": {
        "name": "Glass Maze",
        "desc": ("More polished glass, more confusing reflections."),
        "exits": {"s": "glass_maze", "e": "glass_maze_3", "n": "glass_treasury"},
        "items": [],
    },
    "glass_maze_3": {
        "name": "Glass Maze",
        "desc": ("More polished glass, more confusing reflections."),
        "exits": {"n": "glass_maze", "w": "glass_maze_2"},
        "items": [],
    },
    "glass_treasury": {
        "name": "Glass Treasury",
        "desc": ("A small chamber at the heart of the glass maze. The "
                 "walls here are mirrored on every side. A finely-cut "
                 "glass orb rests on a pedestal."),
        "exits": {"s": "glass_maze_2"},
        "items": ["glass_orb"],
    },
    "stalactite_room": {
        "name": "Stalactite Chamber",
        "desc": ("This is a vast cavern, the ceiling thick with "
                 "stalactites. One particularly large stalactite — "
                 "veined with quartz — hangs within reach."),
        "exits": {"u": "dome_room", "n": "rotunda"},
        "items": ["stalactite"],
    },
    "rotunda": {
        "name": "Rotunda",
        "desc": ("This is a circular antechamber, ringed by twelve "
                 "marble columns. The acoustics are extraordinary — "
                 "your slightest movement returns as a quiet chord. In "
                 "the centre stands one column smaller than the rest, "
                 "topped with a finely worked silver capital."),
        "exits": {"s": "stalactite_room", "e": "junction"},
        "items": ["silver_column"],
    },

    "endgame_entrance": {
        "name": "Threshold of the Endgame",
        "desc": ("You stand before a door of burnished bronze set into "
                 "the bedrock. An inscription in archaic Zorkish reads: "
                 "'Only the Amulet shall pass.' The door has no visible "
                 "lock."),
        "exits": {"w": "dungeon_masters_lair"},
        "items": ["bronze_door"],
        "needs": {"e": "amulet_of_zork"},
    },

    # =================================================================
    #  REGION 10: ENDGAME — Mainframe's seven-room finale
    # =================================================================
    "implementers_hall": {
        "name": "Hall of the Implementers",
        "desc": ("This is a long, comfortable hall lined with portraits "
                 "of four bearded men in tweeds. The plaques beneath "
                 "read: Anderson, Blank, Daniels, Lebling. They appear "
                 "to be watching you, somewhat amused."),
        "exits": {"w": "endgame_entrance", "e": "trial_wisdom"},
        "items": ["portraits"],
    },
    "trial_wisdom": {
        "name": "Trial of Wisdom",
        "desc": ("This is a stark chamber. A disembodied voice fills "
                 "the room: 'Speak the name of the four-letter spell "
                 "that ends a wizard's reign.' (Use SAY to answer.)"),
        "exits": {"w": "implementers_hall"},
        "items": [],
    },
    "trial_mercy": {
        "name": "Trial of Mercy",
        "desc": ("Before you, a small bird lies trapped beneath a "
                 "fallen stone. It would be easy to ignore it. The "
                 "door east is open; the door north lies behind the "
                 "bird."),
        "exits": {"w": "trial_wisdom"},
        "items": ["trapped_bird"],
    },
    "trial_mastery": {
        "name": "Trial of Mastery",
        "desc": ("This is a circular chamber whose far wall bears the "
                 "phrase 'WHO ARE YOU?' carved deep in the stone. The "
                 "answer matters. (SAY <your title>.)"),
        "exits": {"s": "trial_mercy"},
        "items": [],
    },
    "inner_sanctum": {
        "name": "Inner Sanctum",
        "desc": ("This is a small chamber containing a stone altar. "
                 "Upon it rests a single object: the Master's Crown — "
                 "plain iron, polished by centuries of hands."),
        "exits": {"w": "trial_mastery", "e": "masters_throne"},
        "items": ["masters_crown"],
    },
    "masters_throne": {
        "name": "Throne of the Master",
        "desc": ("This is a high vaulted chamber. A simple stone "
                 "throne stands at its centre. As you approach, the "
                 "Dungeon Master appears, smiles, and steps aside. "
                 "'The throne is yours.'"),
        "exits": {"w": "inner_sanctum"},
        "items": ["stone_throne"],
        "endgame_win": True,
    },
}


# =====================================================================
#  ITEMS
# =====================================================================
ITEMS = {
    # Region 1
    "mailbox":      {"name": "small mailbox", "fixed": True, "container": True,
                     "contents": ["leaflet"], "closed": True},
    "leaflet":      {"name": "leaflet", "read":
                     "WELCOME TO ZORK!\n\nZORK is a game of adventure, "
                     "danger, and low cunning. In it you will explore the "
                     "most amazing territory ever seen by mortal man. "
                     "Hardened adventurers have run screaming from the "
                     "terrors contained within.\n\nNo computer should be "
                     "without one!"},
    "bottle":       {"name": "glass bottle", "container": True,
                     "contents": ["water"], "closed": True},
    "water":        {"name": "quantity of water"},
    "sandwich_bag": {"name": "brown sack", "container": True,
                     "contents": ["lunch"], "closed": True},
    "lunch":        {"name": "hot pepper sandwich"},
    "garlic":       {"name": "clove of garlic"},
    "lantern":      {"name": "brass lantern", "light": True, "lit": False,
                     "battery": 330},
    "sword":        {"name": "elvish sword of great antiquity", "weapon": True},
    "trophy_case":  {"name": "trophy case", "fixed": True, "container": True,
                     "contents": [], "closed": True},
    "rug":          {"name": "oriental rug", "fixed": True},
    "rope":         {"name": "coil of rope"},
    "knife":        {"name": "nasty knife", "weapon": True},
    "nest":         {"name": "small bird's nest", "container": True,
                     "contents": ["egg"]},
    "egg":          {"name": "jewel-encrusted egg", "treasure": True,
                     "find_pts": 5, "deposit_pts": 5,
                     "container": True, "closed": True,
                     "contents": ["canary"], "fragile": True},
    "broken_egg":   {"name": "broken jewel-encrusted egg",
                     "treasure": True, "find_pts": 2, "deposit_pts": 2},
    "canary":       {"name": "golden clockwork canary",
                     "treasure": True, "find_pts": 6, "deposit_pts": 6},
    "bauble":       {"name": "beautiful brass bauble",
                     "treasure": True, "find_pts": 5, "deposit_pts": 5},
    "leaves":       {"name": "pile of leaves", "fixed": True},
    "grating":      {"name": "grating", "fixed": True},

    # Region 2
    "scroll":       {"name": "old parchment scroll", "read":
                     "The faded runes glow: 'Speak the hero's name to "
                     "the one-eyed beast — ULYSSES, ODYSSEUS — and he "
                     "shall flee.'"},
    "skeleton":     {"name": "skeleton", "fixed": True, "container": True,
                     "contents": ["key", "rusty_lantern"]},
    "key":          {"name": "skeleton key"},
    "rusty_lantern":{"name": "rusty lantern"},
    "coins":        {"name": "leather bag of coins", "treasure": True,
                     "find_pts": 10, "deposit_pts": 5},
    "silver_chalice":{"name": "silver chalice", "treasure": True,
                      "find_pts": 10, "deposit_pts": 5,
                      "etched": "Year of the Cyclops"},
    "torch":        {"name": "ivory torch", "light": True, "lit": True,
                     "treasure": True, "find_pts": 14, "deposit_pts": 6},
    "platinum_bar": {"name": "platinum bar", "treasure": True,
                     "find_pts": 10, "deposit_pts": 10},

    # Region 4
    "painting":     {"name": "painting (a Flemish masterpiece)",
                     "treasure": True, "find_pts": 7, "deposit_pts": 7},
    "sapphire_bracelet":{"name": "sapphire-encrusted bracelet",
                         "treasure": True, "find_pts": 5, "deposit_pts": 5},

    # Region 5 (coal mine)
    "jade_figurine":{"name": "jade figurine", "treasure": True,
                     "find_pts": 5, "deposit_pts": 5},
    "basket":       {"name": "small basket", "fixed": True,
                     "container": True, "contents": []},
    "coal":         {"name": "lump of coal"},
    "machine":      {"name": "Frobozz Magic Compression Machine",
                     "fixed": True, "container": True, "contents": [],
                     "closed": True},
    "diamond":      {"name": "huge diamond", "treasure": True,
                     "find_pts": 10, "deposit_pts": 10},

    # Region 6 (river/dam)
    "yellow_button":{"name": "yellow button", "fixed": True},
    "blue_button":  {"name": "blue button", "fixed": True},
    "wrench":       {"name": "wrench"},
    "screwdriver":  {"name": "screwdriver"},
    "deflated_boat":{"name": "deflated boat"},
    "boat":         {"name": "magic boat"},  # appears after inflating
    "pump":         {"name": "small air pump"},
    "matchbook":    {"name": "matchbook"},
    "shovel":       {"name": "shovel"},
    "buried_treasure":{"name": "buried treasure (a chest of jewels)",
                       "treasure": True, "find_pts": 15, "deposit_pts": 15},
    "buoy":         {"name": "red buoy", "container": True,
                     "contents": ["emerald"], "closed": True},
    "emerald":      {"name": "large emerald", "treasure": True,
                     "find_pts": 5, "deposit_pts": 5},
    "trunk_of_jewels":{"name": "trunk of jewels", "treasure": True,
                       "find_pts": 15, "deposit_pts": 5},

    # Region 7 (temple/hades)
    "brass_bell":   {"name": "brass bell"},
    "candles":      {"name": "pair of candles", "light": True, "lit": False},
    "black_book":   {"name": "black book", "read":
                     "Commendation of the Dead, by Anonymous.\n"
                     "Use the bell, book, and candles to commune with "
                     "the spirits of the departed."},
    "gold_coffin":  {"name": "gold coffin", "container": True,
                     "contents": ["sceptre"], "closed": True,
                     "treasure": True, "find_pts": 10, "deposit_pts": 15},
    "sceptre":      {"name": "ancient royal sceptre", "treasure": True,
                     "find_pts": 10, "deposit_pts": 15},
    "crystal_skull":{"name": "crystal skull", "treasure": True,
                     "find_pts": 10, "deposit_pts": 10},

    # The thief
    "thief":        {"name": "seedy-looking individual with a large bag",
                     "fixed": True},
    "stiletto":     {"name": "vicious stiletto", "weapon": True},

    # Region 8 — Zork II items
    "spellbook":    {"name": "tattered spellbook", "fixed": True, "read":
                     "The Six F's of Magic (abridged):\n"
                     "  FILCH — pilfer at a distance\n"
                     "  FUDGE — alter the nature of a thing\n"
                     "  FREEZE — render motionless\n"
                     "  FERMENT — induce intoxication\n"
                     "  FLUORESCENCE — light without flame\n"
                     "  FROBIZZ — for emergencies (use with care)\n"
                     "Spells must be cast by speaking the word aloud."},
    "wand":         {"name": "magic wand"},
    "t_shirt":      {"name": "FrobozzCo souvenir T-shirt"},
    "cake_blue":    {"name": "blue piece of cake"},
    "cake_red":     {"name": "red piece of cake"},
    "cake_green":   {"name": "green piece of cake"},
    "cake_orange":  {"name": "orange piece of cake"},
    "bottle_blue":  {"name": "blue glass bottle"},
    "bottle_red":   {"name": "red glass bottle"},
    "bottle_green": {"name": "green glass bottle"},
    "bottle_orange":{"name": "orange glass bottle"},
    "menhir":       {"name": "great stone menhir", "fixed": True},
    "zorkmid":      {"name": "ancient zorkmid coin", "treasure": True,
                     "find_pts": 5, "deposit_pts": 5},
    "rare_book":    {"name": "rare first-edition book", "treasure": True,
                     "find_pts": 6, "deposit_pts": 6,
                     "read": "Frobozz's Annotated History of the "
                             "Flathead Dynasty — first edition, rare."},
    "sarcophagus":  {"name": "stone sarcophagus", "fixed": True,
                     "container": True, "contents": ["jewelled_crown"],
                     "closed": True},
    "jewelled_crown":{"name": "jewelled crown of the Flatheads",
                      "treasure": True, "find_pts": 15, "deposit_pts": 15},
    "oyster":       {"name": "huge closed oyster", "fixed": True,
                     "container": True, "contents": ["pearl"], "closed": True},
    "pearl":        {"name": "lustrous pearl", "treasure": True,
                     "find_pts": 8, "deposit_pts": 8},
    "crystal_sphere":{"name": "crystal sphere", "treasure": True,
                      "find_pts": 12, "deposit_pts": 12},
    "robot":        {"name": "huge mechanical robot", "fixed": True},
    "princess":     {"name": "weeping princess", "fixed": True},
    "unicorn":      {"name": "skittish unicorn", "fixed": True,
                     "container": True, "contents": ["jewelled_collar"],
                     "closed": True},
    "jewelled_collar":{"name": "jewelled collar", "treasure": True,
                       "find_pts": 10, "deposit_pts": 10},
    "bills":        {"name": "stack of zorkmid bills", "treasure": True,
                     "find_pts": 12, "deposit_pts": 12},
    "portrait":     {"name": "portrait of J. Pierpoint Flathead",
                     "treasure": True, "find_pts": 10, "deposit_pts": 10},
    "dragon":       {"name": "red dragon", "fixed": True},
    "deflated_balloon":{"name": "deflated cloth balloon"},
    "balloon":      {"name": "hot-air balloon"},
    "braided_wire": {"name": "length of braided wire"},
    "figurine_volcano":{"name": "carved obsidian figurine", "treasure": True,
                       "find_pts": 6, "deposit_pts": 6},
    "bronze_amulet":{"name": "bronze amulet", "treasure": True,
                     "find_pts": 7, "deposit_pts": 7},
    "paper_note":   {"name": "folded slip of paper", "read":
                     "Scrawled hastily: 'The wizard fears one word — "
                     "FROBIZZ. Speak it should he trouble you.'"},
    "platinum_feather":{"name": "platinum feather", "treasure": True,
                       "find_pts": 10, "deposit_pts": 10},
    "wizard":       {"name": "Wizard of Frobozz", "fixed": True},
    "songbirds_nest":{"name": "songbird's woven nest", "container": True,
                      "contents": []},
    "gnome":        {"name": "cheerful gnome", "fixed": True},
    "magic_key":    {"name": "small magic key"},
    "glass_orb":    {"name": "finely-cut glass orb", "treasure": True,
                     "find_pts": 8, "deposit_pts": 8},
    "stalactite":   {"name": "huge quartz-veined stalactite",
                     "fixed": True},
    "stalactite_piece":{"name": "broken piece of quartz stalactite",
                       "treasure": True, "find_pts": 7, "deposit_pts": 7},
    "silver_column":{"name": "silver-capitalled marble column",
                     "fixed": True},
    "silver_capital":{"name": "silver column capital", "treasure": True,
                     "find_pts": 12, "deposit_pts": 12},

    "bank_plaque":  {"name": "bronze plaque", "fixed": True, "read":
                     "BANK OF ZORK — DEPOSITORY RULES\n"
                     "The curtains of light protect the bank's "
                     "interests. Persons carrying bank property may "
                     "find that the curtains have re-routed them. "
                     "Hint: vault property is magnetic to its rightful "
                     "place. Try a different exit."},

    # Region 9 — Zork III items
    "signpost":     {"name": "weathered signpost", "fixed": True, "read":
                     "Junction. North to the Cliff. East to the "
                     "Aqueduct. Southeast to the Indecorous Room. "
                     "Northeast to the Mirror. Northwest to the Land "
                     "of Shadow. Southwest to the Royal Puzzle. "
                     "Beware the Master."},
    "hooded_figure":{"name": "hooded figure", "fixed": True},
    "shadow_hood":  {"name": "midnight-black hood", "treasure": True,
                     "find_pts": 14, "deposit_pts": 14},
    "mirror":       {"name": "free-standing mirror", "fixed": True},
    "mirror_shard": {"name": "shard of magic mirror", "treasure": True,
                     "find_pts": 10, "deposit_pts": 10},
    "iron_crown":   {"name": "iron crown of Zork", "treasure": True,
                     "find_pts": 14, "deposit_pts": 14},
    "hanging_man":  {"name": "man hanging from a frayed rope", "fixed": True},
    "chest_z3":     {"name": "wooden chest", "container": True,
                     "contents": ["amulet_lesser"], "closed": True},
    "amulet_lesser":{"name": "amulet of regret", "treasure": True,
                     "find_pts": 5, "deposit_pts": 5},
    "amulet_of_zork":{"name": "Amulet of Zork", "treasure": True,
                     "find_pts": 25, "deposit_pts": 25},
    "drowning_woman":{"name": "drowning woman", "fixed": True},
    "vision_sphere":{"name": "crystal vision sphere", "treasure": True,
                     "find_pts": 12, "deposit_pts": 12},
    "dungeon_master":{"name": "Dungeon Master", "fixed": True},

    # Region 10 — Endgame items
    "bronze_door":  {"name": "burnished bronze door", "fixed": True},
    "portraits":   {"name": "portraits of the Implementers", "fixed": True,
                    "read": "Tim Anderson, Marc Blank, Bruce Daniels, "
                            "Dave Lebling. Beneath their portraits, in "
                            "a small brass plaque: 'In gratitude, from "
                            "all who passed below.'"},
    "trapped_bird":{"name": "small trapped bird", "fixed": True},
    "freed_bird":  {"name": "bird perched at your shoulder", "fixed": True},
    "masters_crown":{"name": "Master's Crown", "treasure": True,
                     "find_pts": 50, "deposit_pts": 0,
                     "endgame": True},
    "stone_throne":{"name": "ancient stone throne", "fixed": True},

    # Mainframe Easter eggs / cut-content items
    "welcome_mat":  {"name": "rubber WELCOME mat", "fixed": True, "read":
                     "WELCOME TO DUNGEON!\n"
                     "(Don't track grues in the house.)"},
    "granola_bar":  {"name": "stale FrobozzCo granola bar"},
    "hellhound_warning":{"name": "ominous-looking gnawed bone",
                         "fixed": True, "read":
                         "Tooth-marks suggest something with three sets "
                         "of jaws was here. Recently."},
}


# =====================================================================
#  WORLD STATE
# =====================================================================
class World:
    def __init__(self):
        self.rooms = {k: {**v, "items": list(v.get("items", []))}
                      for k, v in ROOMS.items()}
        self.items = {}
        for k, v in ITEMS.items():
            it = dict(v)
            if "contents" in it:
                it["contents"] = list(it["contents"])
            self.items[k] = it
        self.location = "west_of_house"
        self.inventory = []
        self.score = 0
        self.moves = 0
        self.game_over = False

        # World flags
        self.troll_alive = True
        self.thief_alive = True
        self.cyclops_present = True
        self.rug_moved = False
        self.trapdoor_open = False
        self.rainbow_solid = False
        self.reservoir_drained = False
        self.dam_open = False
        self.boat_inflated = False
        self.in_boat = False
        self.rope_tied = False
        self.thief_loot = []
        self.thief_moves_since = 0
        self.dead_pacified = False

        # Zork II flags
        self.riddle_answered = False
        self.dragon_dead = False
        self.dragon_following = False
        self.menhir_moved = False
        self.princess_freed = False
        self.player_size = "normal"     # tiny / normal / huge
        self.balloon_inflated = False
        self.balloon_burning = False
        self.balloon_altitude = 0       # 0=ground, 1=low, 2=mid, 3=high, 4=top
        self.balloon_pos = "volcano_bottom"
        self.in_balloon = False
        self.wizard_active = True
        self.wizard_neutralised = False
        self.curtain_side = "west"      # 'west' = small_room side, 'east' = depository
        self.oddly_visit_count = 0

        # UX state
        self.description_mode = "verbose"   # verbose / brief / superbrief
        self.visited_rooms = set()
        self.last_command = ""
        self.sword_glow_state = "none"

        # Mortality
        self.death_count = 0
        self.dark_turns = 0      # consecutive turns in a pitch-black room

        # Place thief in his hideout (carries the stiletto)
        self.rooms["thief_hideout"]["items"].append("thief")
        self.rooms["thief_hideout"]["items"].append("stiletto")

    def to_json(self):
        return {k: getattr(self, k) for k in (
            "rooms", "items", "location", "inventory", "score", "moves",
            "troll_alive", "thief_alive", "cyclops_present",
            "rug_moved", "trapdoor_open", "rainbow_solid",
            "reservoir_drained", "dam_open", "boat_inflated", "in_boat",
            "rope_tied", "thief_loot", "thief_moves_since",
            "dead_pacified",
            "riddle_answered", "dragon_dead", "dragon_following",
            "menhir_moved", "princess_freed", "player_size",
            "balloon_inflated", "balloon_burning", "balloon_altitude",
            "balloon_pos", "in_balloon",
            "wizard_active", "wizard_neutralised", "curtain_side",
            "oddly_visit_count",
            "description_mode", "sword_glow_state",
            "death_count", "dark_turns",
        )} | {"visited_rooms": list(self.visited_rooms),
              "last_command": self.last_command}

    def load_json(self, data):
        for k, v in data.items():
            if k == "visited_rooms":
                v = set(v)
            setattr(self, k, v)


# =====================================================================
#  I/O HELPERS
# =====================================================================
def article(name):
    return "An" if name[:1].lower() in "aeiou" else "A"


def wrap(text):
    return "\n".join("\n".join(textwrap.wrap(p, width=COLS)) if p else ""
                     for p in text.split("\n"))


def out(text=""):
    print(wrap(text))


def title():
    print()
    print("ZORK: THE GREAT UNDERGROUND EMPIRE".center(COLS))
    print("Infocom-style terminal adventure, restored 2026".center(COLS))
    print("-" * COLS)
    out("You are about to enter a world of adventure. Type HELP at any "
        "prompt for a list of commands.")
    print("-" * COLS)
    print()


# =====================================================================
#  DYNAMIC EXIT LOGIC
# =====================================================================
def effective_exits(world, room_id):
    """Compute usable exits with all puzzle state applied."""
    room = world.rooms[room_id]
    exits = dict(room.get("exits", {}))

    # Living room trapdoor: hidden until rug moved
    if room_id == "living_room" and not world.rug_moved:
        exits.pop("d", None)

    # Cyclops blocks west exit from cyclops_room until he flees
    if room_id == "cyclops_room":
        if not world.cyclops_present:
            exits["w"] = "living_room"  # cyclops smashed wall

    # End of rainbow: up to aragain_falls only when rainbow solid
    if room_id == "end_of_rainbow" and world.rainbow_solid:
        exits["u"] = "aragain_falls"
    if room_id == "aragain_falls" and world.rainbow_solid:
        exits["e"] = "end_of_rainbow"

    # Reservoir south north passage: only when drained
    if room_id == "reservoir_south" and not world.reservoir_drained:
        exits.pop("n", None)
    if room_id == "reservoir_north" and not world.reservoir_drained:
        exits.pop("s", None)

    # River movement requires boat
    if room.get("river") and not world.in_boat:
        # if you somehow stand on river, no exits
        return {}

    # Grating: locked unless key in inventory (handled by "needs")
    return exits


def is_lit(world, room_id):
    room = world.rooms[room_id]
    if not room.get("dark"):
        return True
    for item_id in world.inventory + room["items"]:
        item = world.items.get(item_id, {})
        if item.get("light") and item.get("lit"):
            return True
    return False


def describe_room(world, force_full=False):
    room = world.rooms[world.location]
    if not is_lit(world, world.location):
        out(f"\n{room['name']}\n")
        out("It is pitch black. You are likely to be eaten by a grue.")
        return
    out(f"\n{room['name']}")
    # Description mode: SUPERBRIEF skips body; BRIEF skips on revisit
    mode = getattr(world, 'description_mode', 'verbose')
    visited = getattr(world, 'visited_rooms', set())
    already = world.location in visited
    if not force_full:
        if mode == "superbrief":
            pass  # name only
        elif mode == "brief" and already:
            pass  # name only on revisit
        else:
            out(room["desc"])
    else:
        out(room["desc"])
    visited.add(world.location)
    world.visited_rooms = visited

    # Special inline messages
    if world.location == "living_room" and world.rug_moved \
            and not world.trapdoor_open:
        out("A closed trap door is visible in the floor.")
    if world.location == "living_room" and world.trapdoor_open:
        out("The trap door is open, revealing a staircase down.")
    if world.location == "troll_room" and world.troll_alive:
        out("A nasty-looking troll, brandishing a bloody axe, blocks all "
            "passages out of the room.")
    if world.location == "cyclops_room" and world.cyclops_present:
        out("A cyclops, who looks prepared to eat horses (much less "
            "mere adventurers), blocks the staircase. From his bearing, "
            "you suspect he is not in a friendly mood.")
    if world.location == "thief_hideout" and world.thief_alive:
        out("There is a seedy-looking individual with a large bag lurking "
            "in the shadows here.")
    if world.location == "land_of_dead" and not world.dead_pacified:
        out("A horde of moaning spirits surrounds you, beseeching you "
            "for release.")
    if world.location == "end_of_rainbow" and world.rainbow_solid:
        out("At the foot of the rainbow is a magnificent pot of gold!")
    if world.location == "dam" and world.dam_open:
        out("The sluice gates are open and water is rushing out.")
    if world.location == "reservoir" and world.reservoir_drained:
        out("The mud is soft and yielding underfoot. Half-buried in it "
            "you can see a heavy trunk.")
    if world.location == "royal_puzzle":
        royal_render(world)
    if world.location == "lava_room":
        out("The gnome whistles tunelessly. Perhaps he is waiting for "
            "something.")

    # Items
    for i in list(room["items"]):
        it = world.items[i]
        if it.get("fixed"):
            continue
        out(f"There is {article(it['name']).lower()} {it['name']} here.")

    # Pot of gold appears as item-on-floor
    if world.location == "end_of_rainbow" and world.rainbow_solid \
            and "pot_of_gold" not in room["items"]:
        world.items.setdefault("pot_of_gold", {
            "name": "pot of gold", "treasure": True,
            "find_pts": 10, "deposit_pts": 11,
        })
        room["items"].append("pot_of_gold")


# =====================================================================
#  ITEM LOOKUP
# =====================================================================
def find_item(world, name, where="any"):
    name = name.lower().strip()
    if not name:
        return None
    candidates = []
    if where in ("any", "inv"):
        candidates += world.inventory
    if where in ("any", "room"):
        candidates += world.rooms[world.location]["items"]
    container_pool = list(world.inventory) + list(world.rooms[world.location]["items"])
    for cid in container_pool:
        c = world.items.get(cid, {})
        if c.get("container") and not c.get("closed"):
            candidates += c.get("contents", [])
    query_tokens = name.split()
    for item_id in candidates:
        it = world.items.get(item_id, {})
        item_name = it.get("name", "").lower()
        if (name == item_id.lower() or
                name in item_name or
                any(name == w for w in item_name.split())):
            return item_id
    # Try matching all query tokens as substrings (multi-word queries)
    if len(query_tokens) > 1:
        for item_id in candidates:
            it = world.items.get(item_id, {})
            item_name = it.get("name", "").lower()
            if all(tok in item_name for tok in query_tokens):
                return item_id
    return None


def remove_item_anywhere(world, item_id):
    if item_id in world.inventory:
        world.inventory.remove(item_id)
        return True
    for room in world.rooms.values():
        if item_id in room["items"]:
            room["items"].remove(item_id)
            return True
    for it in world.items.values():
        if item_id in it.get("contents", []):
            it["contents"].remove(item_id)
            return True
    return False


# =====================================================================
#  COMMANDS — MOVEMENT
# =====================================================================
DIRECTIONS = {
    "n": "n", "north": "n",
    "s": "s", "south": "s",
    "e": "e", "east": "e",
    "w": "w", "west": "w",
    "u": "u", "up": "u",
    "d": "d", "down": "d",
    "ne": "ne", "nw": "nw", "se": "se", "sw": "sw",
}


def cmd_go(world, direction):
    direction = DIRECTIONS.get(direction, direction)
    room = world.rooms[world.location]

    # Curtain of light traversal
    if curtain_traverse(world, direction):
        # If we entered curtain_passage, show it
        if world.location == "curtain_passage":
            describe_room(world)
        return

    # Balloon flight
    if world.in_balloon:
        if direction == "u":
            cmd_balloon_up(world)
            return
        if direction == "d":
            cmd_balloon_down(world)
            return
        if direction == "e":
            cmd_balloon_disembark(world, "e")
            return
        if direction == "w":
            cmd_balloon_disembark(world, "w")
            return

    exits = effective_exits(world, world.location)

    # Carousel: scramble the direction
    if world.location == "carousel_room" and direction != "u":
        direction = carousel_scramble(world, direction)

    previous_room = world.location

    if direction not in exits:
        # Some helpful messages
        if world.location == "living_room" and direction == "d":
            if not world.rug_moved:
                out("You can't go that way.")
            else:
                world.trapdoor_open = True
                world.location = "cellar"
                out("You open the trap door and descend the stairs.")
                describe_room(world)
            return
        if room.get("river") and not world.in_boat:
            out("You can't walk on water.")
            return
        out("You can't go that way.")
        return

    if world.location == "troll_room" and world.troll_alive and direction != "s":
        out("The troll fends you off with a menacing gesture.")
        return
    if world.location == "cyclops_room" and world.cyclops_present \
            and direction not in ("nw", "w"):
        out("The cyclops moves to block the staircase.")
        return
    if world.location == "land_of_dead" and not world.dead_pacified \
            and direction != "n":
        out("The wailing spirits press around you. There's no path "
            "through them.")
        return

    # 'needs' requirements (rope, key, etc.)
    needs = room.get("needs", {})
    if direction in needs:
        needed = needs[direction]
        if needed not in world.inventory and needed != "rope_tied":
            if needed == "rope":
                if not world.rope_tied:
                    out("It looks like a long way down. You'd need to "
                        "tie a rope to the railing.")
                    return
            elif needed == "key":
                out("The grating above is locked. You need a key.")
                return
            else:
                out(f"You can't go that way without {needed}.")
                return

    # Dome down requires rope tied to railing
    if world.location == "dome_room" and direction == "d" and not world.rope_tied:
        out("It looks like a long way down. You'd need to tie a rope to "
            "the railing first.")
        return

    # Slide is one-way
    if world.location == "slide_room" and direction == "e":
        out("You step onto the slide and zip down with a whoop. After a "
            "long ride you land with a thump.")

    world.location = exits[direction]
    # Dragon follows if we lured him
    dragon_follow_tick(world, previous_room)
    describe_room(world)
    # Vampire bat: grabs us if we just entered the bat room without garlic
    bat_check(world, previous_room)


# =====================================================================
#  COMMANDS — INVENTORY
# =====================================================================
def cmd_look(world):
    describe_room(world, force_full=True)


def cmd_inventory(world):
    if not world.inventory:
        out("You are empty-handed.")
        return
    out("You are carrying:")
    for i in world.inventory:
        it = world.items[i]
        line = f"  {article(it['name'])} {it['name']}"
        if it.get("light"):
            line += " (providing light)" if it.get("lit") else " (turned off)"
        out(line)
        if it.get("container") and not it.get("closed") and it.get("contents"):
            for c in it["contents"]:
                cn = world.items[c]['name']
                out(f"    {article(cn)} {cn}")


def cmd_take(world, target):
    if not target:
        out("Take what?")
        return
    if target.lower() == "all":
        any_taken = False
        for i in list(world.rooms[world.location]["items"]):
            it = world.items[i]
            if it.get("fixed"):
                continue
            world.rooms[world.location]["items"].remove(i)
            world.inventory.append(i)
            out(f"  {it['name']}: Taken.")
            if it.get("treasure"):
                world.score += it.get("find_pts", 5)
            any_taken = True
        if not any_taken:
            out("There is nothing here to take.")
        return

    item_id = find_item(world, target, where="room")
    if not item_id:
        item_id = find_item(world, target)
        if item_id and item_id in world.inventory:
            out("You already have that.")
            return
        out("You don't see that here.")
        return
    item = world.items[item_id]
    if item.get("fixed"):
        out(f"The {item['name']} is firmly fixed in place.")
        return
    room = world.rooms[world.location]
    if item_id in room["items"]:
        room["items"].remove(item_id)
    else:
        for cid in world.inventory + room["items"]:
            c = world.items.get(cid, {})
            if item_id in c.get("contents", []):
                c["contents"].remove(item_id)
                break
    world.inventory.append(item_id)
    out("Taken.")
    if item.get("treasure"):
        pts = item.get("find_pts", 5)
        world.score += pts
        out(f"[Your score has just gone up by {pts} points.]")


def cmd_drop(world, target):
    if not target:
        out("Drop what?")
        return
    item_id = find_item(world, target, where="inv")
    if not item_id:
        out("You aren't carrying that.")
        return
    world.inventory.remove(item_id)
    world.rooms[world.location]["items"].append(item_id)
    out("Dropped.")
    # Auto-deposit in open trophy case if dropped in living room
    if world.location == "living_room" and world.items[item_id].get("treasure"):
        tc = world.items["trophy_case"]
        if not tc.get("closed"):
            world.rooms[world.location]["items"].remove(item_id)
            tc["contents"].append(item_id)
            pts = world.items[item_id].get("deposit_pts", 5)
            world.score += pts
            out(f"You place the {world.items[item_id]['name']} in the "
                f"trophy case.")
            out(f"[Your score has just gone up by {pts} points.]")


def cmd_put(world, what, where):
    if not what or not where:
        out("Put what in what?")
        return
    item_id = find_item(world, what, where="inv")
    if not item_id:
        out("You aren't carrying that.")
        return
    container_id = find_item(world, where)
    if not container_id:
        out("You don't see that here.")
        return
    container = world.items[container_id]
    if not container.get("container"):
        out(f"You can't put things in the {container['name']}.")
        return
    if container.get("closed"):
        out(f"The {container['name']} is closed.")
        return

    # Coal-in-machine puzzle
    if container_id == "machine":
        world.inventory.remove(item_id)
        container["contents"].append(item_id)
        out(f"The {world.items[item_id]['name']} is now in the machine.")
        return

    world.inventory.remove(item_id)
    container["contents"].append(item_id)
    out("Done.")
    # Trophy case scoring
    if container_id == "trophy_case" and world.items[item_id].get("treasure"):
        pts = world.items[item_id].get("deposit_pts", 5)
        world.score += pts
        out(f"[Your score has just gone up by {pts} points.]")


def cmd_examine(world, target):
    if not target:
        out("Examine what?")
        return
    item_id = find_item(world, target)
    if not item_id:
        out("You don't see that here.")
        return
    item = world.items[item_id]
    name = item["name"]
    out(f"It is {article(name).lower()} {name}.")
    if item.get("etched"):
        out(f"Etched on the surface: '{item['etched']}'.")
    if item.get("container"):
        if item.get("closed"):
            out("It is closed.")
        else:
            if item.get("contents"):
                out("It contains:")
                for c in item["contents"]:
                    cn = world.items[c]["name"]
                    out(f"  {article(cn)} {cn}")
            else:
                out("It is empty.")
    if item.get("light"):
        out("It is " + ("lit." if item.get("lit") else "not lit."))


def cmd_open(world, target):
    item_id = find_item(world, target or "")
    if not target:
        out("Open what?")
        return
    if not item_id:
        # Special handling for bronze door (Endgame)
        if world.location == "endgame_entrance" and \
                ("door" in (target or "").lower() or "bronze" in (target or "").lower()):
            cmd_open_bronze_door(world)
            return
        out("You don't see that here.")
        return
    if item_id == "oyster":
        cmd_open_oyster(world)
        return
    if item_id == "bronze_door":
        cmd_open_bronze_door(world)
        return
    if item_id == "egg":
        cmd_open_egg(world)
        return
    item = world.items[item_id]
    if not item.get("container"):
        out("You can't open that.")
        return
    if not item.get("closed"):
        out("It is already open.")
        return
    item["closed"] = False
    if item.get("contents"):
        out(f"Opening the {item['name']} reveals:")
        for c in item["contents"]:
            cn = world.items[c]['name']
            out(f"  {article(cn)} {cn}")
    else:
        out(f"The {item['name']} is empty.")


def cmd_close(world, target):
    item_id = find_item(world, target or "")
    if not target:
        out("Close what?")
        return
    if not item_id:
        out("You don't see that here.")
        return
    item = world.items[item_id]
    if not item.get("container"):
        out("You can't close that.")
        return
    if item.get("closed"):
        out("It is already closed.")
        return
    item["closed"] = True
    out(f"The {item['name']} is now closed.")


def cmd_read(world, target):
    item_id = find_item(world, target or "")
    if not target:
        out("Read what?")
        return
    if not item_id:
        out("You don't see that here.")
        return
    item = world.items[item_id]
    if "read" not in item:
        out("There is nothing written on it.")
        return
    out(item["read"])


# =====================================================================
#  COMMANDS — LIGHT / SPECIAL ACTIONS
# =====================================================================
def cmd_light(world, target):
    item_id = find_item(world, target or "lantern", where="inv")
    if not item_id:
        out("You aren't carrying that.")
        return
    item = world.items[item_id]
    if not item.get("light"):
        out("You can't light that.")
        return
    if item.get("lit"):
        out("It is already on.")
        return
    if item_id == "candles":
        if "matchbook" not in world.inventory:
            out("You have nothing to light them with.")
            return
    item["lit"] = True
    out(f"The {item['name']} is now on.")
    if world.rooms[world.location].get("dark"):
        describe_room(world)


def cmd_unlight(world, target):
    item_id = find_item(world, target or "lantern", where="inv")
    if not item_id:
        out("You aren't carrying that.")
        return
    item = world.items[item_id]
    if not item.get("light"):
        out("You can't turn that off.")
        return
    if not item.get("lit"):
        out("It is already off.")
        return
    item["lit"] = False
    out(f"The {item['name']} is now off.")


def cmd_move(world, target):
    if not target:
        out("Move what?")
        return
    t = target.lower()
    if "rug" in t and world.location == "living_room":
        if world.rug_moved:
            out("The rug is already moved aside.")
            return
        world.rug_moved = True
        out("With a great effort, the rug is moved to one side of the "
            "room, revealing the dusty cover of a closed trap door.")
        return
    if "leaves" in t and world.location == "forest_clearing":
        room = world.rooms["forest_clearing"]
        if "leaves" in room["items"]:
            room["items"].remove("leaves")
            # nothing under them in this implementation
        out("In disturbing the leaves, a beam of sunlight strikes the "
            "ground. There is nothing under the leaves but soil.")
        return
    out("You can't move that.")


def cmd_dig(world, target):
    if world.location != "sandy_beach":
        out("Digging here would be pointless.")
        return
    if "shovel" not in world.inventory:
        out("You have nothing to dig with.")
        return
    room = world.rooms["sandy_beach"]
    if "buried_treasure" in room["items"]:
        out("You have already uncovered the treasure.")
        return
    room["items"].append("buried_treasure")
    out("You dig in the moist sand. After some effort, you uncover a "
        "small chest!")


def cmd_attack(world, target, weapon_name=None):
    target = (target or "").lower()

    # Shadow figure (Zork III)
    if world.location == "land_of_shadow" and \
            ("shadow" in target or "figure" in target or "hooded" in target):
        cmd_shadow_duel(world)
        return

    # Troll
    if world.location == "troll_room" and world.troll_alive \
            and "troll" in target:
        weapon = next((i for i in world.inventory
                       if world.items[i].get("weapon")), None)
        if not weapon:
            out("Attacking the troll with your bare hands is suicidal.")
            return
        out(f"You swing your {world.items[weapon]['name']} at the troll.")
        roll = random.random()
        if roll < 0.05:
            die(world, "troll")
            return
        if roll < 0.50:
            out("A glancing blow! The troll snarls and swings back, missing.")
        elif roll < 0.80:
            out("A solid hit! The troll staggers, dripping blood.")
        else:
            out("The troll, disarmed, lets out a final cry and crumples "
                "to the floor.")
            world.troll_alive = False
            world.rooms["troll_room"]["items"].append("axe")
            world.items.setdefault("axe", {"name": "bloody axe", "weapon": True})
        return

    # Thief
    if world.location == "thief_hideout" and world.thief_alive \
            and ("thief" in target or "individual" in target):
        weapon = next((i for i in world.inventory
                       if world.items[i].get("weapon")), None)
        if not weapon:
            out("The thief snickers and parries your bare-handed attack "
                "easily.")
            return
        out(f"You lunge at the thief with your {world.items[weapon]['name']}.")
        roll = random.random()
        if roll < 0.04:
            die(world, "thief")
            return
        if roll < 0.45:
            out("The thief is too quick. He nicks you with his stiletto "
                "and laughs.")
        elif roll < 0.80:
            out("You score a hit. The thief winces but recovers.")
        else:
            out("Your blade finds its mark. The thief gasps, clutches his "
                "side, and drops dead, scattering his loot across the floor.")
            world.thief_alive = False
            # Drop thief loot here
            room = world.rooms["thief_hideout"]
            if "thief" in room["items"]:
                room["items"].remove("thief")
            for t in world.thief_loot:
                room["items"].append(t)
            world.thief_loot = []
        return

    # Cyclops (almost never works)
    if world.location == "cyclops_room" and world.cyclops_present \
            and "cyclops" in target:
        if random.random() < 0.5:
            die(world, "cyclops")
            return
        out("The cyclops, amused by your impudence, swats you aside. "
            "Perhaps a different approach is called for.")
        return

    # Dragon — direct attack is suicidal
    if world.location == "dragon_lair" and not getattr(world, 'dragon_dead', False) \
            and "dragon" in target:
        die(world, "dragon")
        return

    out("There is nothing here to attack.")


# =====================================================================
#  COMMANDS — RIVER / DAM / RAINBOW / DEAD
# =====================================================================
def cmd_wave(world, target):
    t = (target or "").lower()
    if "sceptre" in t or "scepter" in t:
        if "sceptre" not in world.inventory:
            out("You don't have the sceptre.")
            return
        if world.location == "end_of_rainbow":
            world.rainbow_solid = True
            out("Suddenly, the rainbow appears to become solid and, "
                "I venture, walkable. At its foot, a pot of gold "
                "materialises.")
            world.items.setdefault("pot_of_gold", {
                "name": "pot of gold", "treasure": True,
                "find_pts": 10, "deposit_pts": 11,
            })
            if "pot_of_gold" not in world.rooms["end_of_rainbow"]["items"]:
                world.rooms["end_of_rainbow"]["items"].append("pot_of_gold")
            return
        out("The sceptre glows faintly, but nothing happens here.")
        return
    out("You wave it about. Nothing happens.")


def cmd_push(world, target):
    t = (target or "").lower()
    if "yellow" in t and world.location == "dam":
        if "wrench" not in world.inventory and not world.dam_open:
            world.dam_open = True
            out("Click. The sluice gates fly open and the reservoir "
                "begins to drain. The water level downstream rises.")
            world.reservoir_drained = True
            return
        out("Click. Nothing else happens.")
        return
    if "blue" in t and world.location == "maintenance_room":
        out("A loud whirring sound briefly fills the room, then ceases.")
        return
    if "rug" in t:
        return cmd_move(world, target)
    out("Pushing that accomplishes nothing.")


def cmd_inflate(world, target):
    t = (target or "").lower()
    if "boat" in t or "raft" in t:
        if "deflated_boat" not in world.inventory:
            out("You don't have the boat.")
            return
        if "pump" not in world.inventory:
            out("You have no air pump.")
            return
        world.inventory.remove("deflated_boat")
        world.inventory.append("boat")
        world.boat_inflated = True
        out("The boat inflates into a sturdy magic raft.")
        return
    out("You can't inflate that.")


def cmd_launch(world):
    if not world.boat_inflated or "boat" not in world.inventory:
        out("You have no boat to launch.")
        return
    # Launch only at river-adjacent shores
    if world.location == "dam_base":
        world.in_boat = True
        world.location = "frigid_river_1"
        out("You launch the boat. The current catches it gently.")
        describe_room(world)
        return
    if world.location in ("white_cliffs_n", "sandy_beach"):
        world.in_boat = True
        # Translate shore -> nearest river segment
        world.location = "frigid_river_2" if world.location == "white_cliffs_n" else "frigid_river_3"
        out("You launch the boat. The river takes you.")
        describe_room(world)
        return
    out("There is no place to launch a boat here.")


def cmd_land(world, target):
    if not world.in_boat:
        out("You aren't in the boat.")
        return
    if world.location == "frigid_river_1":
        world.in_boat = False
        world.location = "dam_base"
    elif world.location == "frigid_river_2":
        world.in_boat = False
        world.location = "white_cliffs_n"
    elif world.location == "frigid_river_3":
        world.in_boat = False
        world.location = "sandy_beach"
    else:
        out("There is nowhere to land here.")
        return
    out("You step out of the boat and onto land.")
    describe_room(world)


def cmd_tie(world, what, where):
    if not what:
        out("Tie what?")
        return
    if "rope" not in (what or "").lower():
        out("You can't tie that.")
        return
    if world.location != "dome_room":
        out("There is nothing here to tie a rope to.")
        return
    if "rope" not in world.inventory:
        out("You don't have a rope.")
        return
    world.rope_tied = True
    out("The rope is tied securely to the wooden railing. The end "
        "dangles down into the room below.")


def cmd_ring(world, target):
    if "bell" not in (target or "").lower():
        out("Ring what?")
        return
    if "brass_bell" not in world.inventory:
        out("You don't have the bell.")
        return
    if world.location == "land_of_dead":
        # Step 1 of ritual; full ritual completed via subsequent actions
        out("The bell rings out, clear and brass. The spirits draw back, "
            "but do not depart.")
        if "candles" in world.inventory and world.items["candles"].get("lit") \
                and "black_book" in world.inventory:
            world.dead_pacified = True
            out("As you intone the words of the black book by candlelight, "
                "the spirits sigh in unison and dissolve into a pale mist. "
                "You may now pass freely.")
        return
    out("The bell clangs hollowly. Nothing happens.")


def cmd_say(world, words):
    if not words:
        out("Say what?")
        return
    w = words.lower()
    if any(name in w for name in ("ulysses", "odysseus")):
        if world.location == "cyclops_room" and world.cyclops_present:
            world.cyclops_present = False
            out("The cyclops, hearing the name of his old nemesis, panics "
                "and smashes through the west wall before fleeing. A new "
                "passage west has been opened!")
            return
        out("That name has no effect here.")
        return
    if "hello" in w or "sailor" in w:
        out("Nothing happens.")
        return
    out("Nothing happens.")


def cmd_turn_machine(world):
    if world.location != "machine_room":
        out("There is no machine here.")
        return
    m = world.items["machine"]
    if not m.get("closed"):
        out("You must close the lid first.")
        return
    contents = list(m.get("contents", []))
    if "coal" in contents:
        m["contents"] = [c for c in contents if c != "coal"]
        m["contents"].append("diamond")
        m["closed"] = False
        out("The machine whirs and shudders. The lid pops open, revealing "
            "a brilliant, hand-sized diamond where the coal once was.")
        return
    out("The machine grinds, but produces nothing of interest.")


# =====================================================================
#  ZORK II MECHANICS — Carousel, Wizard, Bank, Balloon, Cake, etc.
# =====================================================================
WIZARD_SPELLS = ["filch", "fudge", "freeze", "ferment", "fluorescence", "fumble"]
WIZARD_ROOMS = {"wizards_workshop", "cliff_path", "carousel_room",
                "tea_room", "menhir_room", "riddle_room", "pearl_room",
                "marble_hallway", "topiary_maze", "robot_room"}


def carousel_scramble(world, requested_dir):
    """When leaving carousel, the room has rotated — direction is random."""
    if world.location != "carousel_room":
        return requested_dir
    room = world.rooms["carousel_room"]
    if requested_dir == "u":  # up is fixed (escape back)
        return "u"
    valid = [d for d in room["exits"] if d != "u"]
    chosen = random.choice(valid)
    if chosen != requested_dir:
        out("The carousel room rotates dizzyingly. You stagger out "
            "somewhere unexpected.")
    return chosen


def wizard_tick(world):
    if not world.wizard_active or world.wizard_neutralised:
        return
    if world.location not in WIZARD_ROOMS:
        return
    if random.random() >= 0.18:
        return
    spell = random.choice(WIZARD_SPELLS)
    out(f"\n*** The Wizard of Frobozz materialises with a flourish! He "
        f"points a withered finger at you and intones: '{spell.upper()}!' ***")
    if spell == "filch":
        if world.inventory:
            stolen = random.choice(world.inventory)
            world.inventory.remove(stolen)
            world.rooms["wizards_workshop"]["items"].append(stolen)
            out(f"Your {world.items[stolen]['name']} vanishes from your "
                "grasp and reappears in his workshop.")
        else:
            out("Nothing happens — you have nothing worth filching.")
    elif spell == "fudge":
        out("A momentary nausea passes. Nothing seems different.")
    elif spell == "freeze":
        out("Your limbs lock up for a moment. The wizard cackles and "
            "vanishes. (One turn lost.)")
    elif spell == "ferment":
        out("The room spins. When it stops, you have stumbled in a "
            "different direction.")
        exits = list(effective_exits(world, world.location).values())
        if exits:
            world.location = random.choice(exits)
            describe_room(world)
            return
    elif spell == "fluorescence":
        out("Pale green light bathes the room. It will linger briefly.")
    elif spell == "fumble":
        if world.inventory:
            dropped = random.choice(world.inventory)
            world.inventory.remove(dropped)
            world.rooms[world.location]["items"].append(dropped)
            out(f"Your fingers betray you. You drop {world.items[dropped]['name']}.")
    out("The wizard cackles and vanishes in a puff of mauve smoke.")


def cmd_cast(world, spell, target=None):
    spell = (spell or "").lower().strip()
    if spell not in WIZARD_SPELLS and spell != "frobizz":
        out(f"You don't know any spell called '{spell}'.")
        return
    if "wand" not in world.inventory and "spellbook" not in world.inventory:
        out("You need the wand or the spellbook to cast spells.")
        return
    out(f"You raise your hand and intone: '{spell.upper()}!'")
    if spell == "frobizz":
        if world.wizard_active and not world.wizard_neutralised:
            world.wizard_neutralised = True
            out("There is a thunderclap. The Wizard's voice cries out "
                "from nowhere — 'NOT THAT WORD!' — and then is "
                "silenced. You sense his power is broken.")
        else:
            out("The word echoes, but nothing happens.")
        return
    out("The spell flickers and dies. Amateur work.")


def carousel_tick(world, requested_dir):
    """Called from cmd_go before applying movement out of carousel."""
    if world.location == "carousel_room" and requested_dir != "u":
        return carousel_scramble(world, requested_dir)
    return requested_dir


def cmd_say_zorkii(world, words):
    """Handle Zork-II-specific spoken words. Returns True if handled."""
    w = (words or "").lower()
    if "man" in w and world.location == "riddle_room":
        if not world.riddle_answered:
            world.riddle_answered = True
            world.rooms["riddle_room"]["exits"]["e"] = "treasure_room_zorkii"
            # Lazily add the treasure room
            world.rooms.setdefault("treasure_room_zorkii", {
                "name": "Riddle Chamber",
                "desc": ("This chamber lies beyond the riddle. A small "
                         "altar holds a glowing chalice."),
                "exits": {"w": "riddle_room"},
                "items": ["glowing_chalice"],
            })
            world.items.setdefault("glowing_chalice", {
                "name": "glowing crystal chalice", "treasure": True,
                "find_pts": 12, "deposit_pts": 12,
            })
            out("The stone face nods solemnly. 'Pass.' A passage opens "
                "to the east.")
            return True
        out("The face is silent — you have already answered.")
        return True
    if w in ("frobizz", "frobiz", "frob"):
        cmd_cast(world, "frobizz")
        return True
    if w in WIZARD_SPELLS:
        cmd_cast(world, w)
        return True
    return False


def cmd_eat_cake(world, item_id):
    """Coloured cakes change the player's size."""
    effects = {
        "cake_blue":   ("shrink", "You shrink to about a tenth of your "
                                  "former size."),
        "cake_red":    ("grow",   "You grow to giant proportions, head "
                                  "scraping the ceiling."),
        "cake_green":  ("poison", "The cake is bitter. You feel ill."),
        "cake_orange": ("normal", "Your body returns to its normal size."),
    }
    eff = effects[item_id][0]
    out(effects[item_id][1])
    if eff == "shrink":
        world.player_size = "tiny"
    elif eff == "grow":
        world.player_size = "huge"
    elif eff == "normal":
        world.player_size = "normal"
    elif eff == "poison":
        world.inventory.remove(item_id)
        if random.random() < 0.4:
            die(world, "poison")
            return
    if item_id in world.inventory:
        world.inventory.remove(item_id)


def cmd_open_oyster(world):
    oyster = world.items["oyster"]
    if not oyster.get("closed"):
        out("The oyster is already open.")
        return
    if "knife" not in world.inventory and "stiletto" not in world.inventory:
        out("The oyster is clamped tightly shut. You need a sharp blade "
            "to pry it open.")
        return
    oyster["closed"] = False
    out("You wedge the blade into the oyster and force it open. Inside, "
        "nestled in iridescent flesh, lies a lustrous pearl.")


def cmd_push_menhir(world):
    if world.location != "menhir_room":
        out("There is nothing here to push.")
        return
    if world.menhir_moved:
        out("The menhir has already been moved.")
        return
    world.menhir_moved = True
    room = world.rooms["menhir_room"]
    # Reveal a small treasure beneath
    world.items.setdefault("ancient_coin", {
        "name": "ancient gold coin", "treasure": True,
        "find_pts": 8, "deposit_pts": 8,
    })
    if "ancient_coin" not in room["items"]:
        room["items"].append("ancient_coin")
    out("With straining muscles you tilt the great menhir. Beneath it, "
        "set into the floor, gleams an ancient gold coin!")


def cmd_lead(world, what):
    w = (what or "").lower()
    if "dragon" in w:
        if world.location != "dragon_lair":
            out("There is no dragon here to lead.")
            return
        if world.dragon_dead:
            out("The dragon is dead.")
            return
        world.dragon_following = True
        out("The dragon, intrigued, follows you. (Move into the next room.)")
        return
    out("You can't lead that.")


def dragon_follow_tick(world, previous_room):
    if not world.dragon_following or world.dragon_dead:
        return
    if previous_room == "dragon_lair" and world.location == "ice_room":
        out("The dragon, enraged, breathes fire upon the ice. The "
            "chamber fills with steam, and the ice melts into a deep "
            "pool. The dragon, hissing in fury, slides into the water "
            "and drowns.")
        world.dragon_dead = True
        world.dragon_following = False
        world.rooms["dragon_lair"]["items"].remove("dragon") \
            if "dragon" in world.rooms["dragon_lair"]["items"] else None
        # Drop the treasure
        world.items.setdefault("dragons_egg", {
            "name": "iridescent dragon egg", "treasure": True,
            "find_pts": 10, "deposit_pts": 10,
        })
        world.rooms["ice_room"]["items"].append("dragons_egg")
        out("Where the dragon vanished, an iridescent egg bobs to the "
            "surface.")


def cmd_free_unicorn(world):
    if world.location != "princess_room":
        out("There is no unicorn here.")
        return
    if world.princess_freed:
        out("The princess and unicorn have already departed.")
        return
    if "lunch" in world.inventory or "garlic" in world.inventory:
        # Feed the unicorn — it surrenders the collar
        food = "lunch" if "lunch" in world.inventory else "garlic"
        world.inventory.remove(food)
        # take collar
        unicorn = world.items["unicorn"]
        unicorn["closed"] = False
        world.rooms["princess_room"]["items"].append("jewelled_collar")
        world.princess_freed = True
        out("The unicorn approaches and eagerly accepts the food. As it "
            "feeds, the jewelled collar slips from its neck.")
        return
    out("The unicorn shies away from you.")


# --------- Balloon ---------
BALLOON_PATH = ["volcano_bottom", "volcano_air_1", "volcano_air_2",
                "volcano_air_3", "volcano_top"]


def cmd_inflate_balloon(world):
    if "deflated_balloon" not in world.inventory and \
            "deflated_balloon" not in world.rooms[world.location]["items"]:
        out("There is no balloon here.")
        return
    # Need braided wire as a fuse and matchbook for ignition
    if "braided_wire" not in world.inventory:
        out("You need the braided wire to fashion a fuse.")
        return
    if "matchbook" not in world.inventory:
        out("You need matches to light the burner.")
        return
    if "deflated_balloon" in world.inventory:
        world.inventory.remove("deflated_balloon")
    else:
        world.rooms[world.location]["items"].remove("deflated_balloon")
    world.inventory.append("balloon")
    world.balloon_inflated = True
    out("You attach the braided wire as a fuse to the receptacle, "
        "strike a match, and ignite the burner. The balloon billows "
        "and rises taut, straining at its tether.")


def cmd_board_balloon(world):
    if not world.balloon_inflated:
        out("The balloon is not inflated.")
        return
    if world.location != "volcano_bottom" and not world.in_balloon:
        out("There is no balloon here to board.")
        return
    world.in_balloon = True
    out("You climb into the wicker receptacle. The balloon strains "
        "against its mooring.")


def cmd_balloon_up(world):
    if not world.in_balloon:
        out("You aren't in the balloon.")
        return
    if world.balloon_altitude < 4:
        world.balloon_altitude += 1
        world.location = BALLOON_PATH[world.balloon_altitude]
        describe_room(world)
    else:
        out("You can rise no further.")


def cmd_balloon_down(world):
    if not world.in_balloon:
        out("You aren't in the balloon.")
        return
    if world.balloon_altitude > 0:
        world.balloon_altitude -= 1
        world.location = BALLOON_PATH[world.balloon_altitude]
        describe_room(world)
    else:
        out("The balloon is already grounded.")


def cmd_balloon_disembark(world, target_dir="e"):
    if not world.in_balloon:
        out("You aren't in the balloon.")
        return
    air_to_ledge = {
        "volcano_air_1": "ledge_low",
        "volcano_air_2": "ledge_mid" if target_dir == "e" else "ledge_mid_w",
        "volcano_air_3": "ledge_high",
    }
    if world.location not in air_to_ledge:
        out("There is no ledge alongside you.")
        return
    world.in_balloon = False
    world.location = air_to_ledge[world.location]
    out("You step carefully out onto the ledge.")
    describe_room(world)


def cmd_reboard_balloon(world):
    """From a ledge, the balloon is right there — board it again."""
    ledge_to_air = {
        "ledge_low": ("volcano_air_1", 1),
        "ledge_mid": ("volcano_air_2", 2),
        "ledge_mid_w": ("volcano_air_2", 2),
        "ledge_high": ("volcano_air_3", 3),
    }
    if world.location not in ledge_to_air:
        out("There is no balloon here.")
        return
    world.location, world.balloon_altitude = ledge_to_air[world.location]
    world.in_balloon = True
    out("You step back into the balloon's wicker basket.")
    describe_room(world)


# --------- Bank of Zork curtain ---------
BANK_TREASURES = {"bills", "portrait"}


def carrying_bank_property(world):
    return any(i in BANK_TREASURES for i in world.inventory)


def curtain_traverse(world, direction):
    """
    The Bank of Zork curtain puzzle.

    Layout:
        Marble Hallway --e-- Bank Entrance (lobby)
                                 |  \\
                              N(α) W(β)
                                 |    \\
                              Vault   Viewing Room
                            (S/E exits) (E exit)

    Rules:
      * Entering vault N from lobby:        always succeeds.
      * Leaving vault S (the obvious way):
          empty       → lobby   (success)
          with prop   → chairman's office (trap)
      * Leaving vault E (the back curtain):
          empty       → viewing_room
          with prop   → lobby   (the escape)
      * Lobby W → viewing_room: empty only; with prop bounces.
      * Viewing_room E → lobby: empty only; with prop sends back to
        viewing_room with the line "the curtain rejects you."
      * Chairman's office: no exits until bank property is dropped.
        Then a curtain reopens south to the lobby.
    """
    carrying = carrying_bank_property(world)
    loc = world.location

    # Lobby N → vault (always)
    if loc == "bank_entrance" and direction == "n":
        world.location = "depository"
        out("You step through the northern curtain. Colours blur, then "
            "you find yourself in the vault.")
        describe_room(world)
        return True

    # Lobby W → viewing room (only when empty-handed of bank treasure)
    if loc == "bank_entrance" and direction == "w":
        if carrying:
            out("You step into the western curtain — but with bank "
                "property in hand, the curtain rebuffs you. You are "
                "thrown back into the lobby.")
            return True
        world.location = "viewing_room"
        out("You step through the western curtain into a small "
            "observation room.")
        describe_room(world)
        return True

    # Vault S → lobby OR chairman's office
    if loc == "depository" and direction == "s":
        if carrying:
            world.location = "chairman_office"
            out("As you step into the southern curtain, the colours "
                "shimmer in a new pattern. You emerge somewhere "
                "you did not expect.")
            describe_room(world)
            return True
        world.location = "bank_entrance"
        out("You step through the southern curtain back into the lobby.")
        describe_room(world)
        return True

    # Vault E → viewing_room OR lobby (escape with property)
    if loc == "depository" and direction == "e":
        if carrying:
            world.location = "bank_entrance"
            out("You step through the eastern curtain. With bank "
                "property in hand, the curtain seems to recognise you "
                "as a customer — and discharges you politely into the "
                "lobby.")
            describe_room(world)
            return True
        world.location = "viewing_room"
        out("You step through the eastern curtain into the observation "
            "room.")
        describe_room(world)
        return True

    # Viewing room E → lobby
    if loc == "viewing_room" and direction == "e":
        if carrying:
            out("The curtain rejects you. You stagger back into the "
                "viewing room.")
            return True
        world.location = "bank_entrance"
        out("You step through the curtain into the bank lobby.")
        describe_room(world)
        return True

    # Chairman's office — escape only after dropping property
    if loc == "chairman_office":
        if direction == "s":
            if carrying:
                out("The walls are blank. There is no exit while you "
                    "carry bank property.")
                return True
            world.location = "bank_entrance"
            out("A new curtain shimmers into being and you step "
                "through it into the lobby.")
            describe_room(world)
            return True

    return False


# =====================================================================
#  ZORK III MECHANICS — Shadow Duel, Mirror, Cliff (Time), Puzzle
# =====================================================================
def cmd_shadow_duel(world):
    """Attacking the hooded figure: each blow exchanges damage. After
    enough rounds the figure falls and drops the midnight hood."""
    if world.location != "land_of_shadow":
        return False
    weapon = next((i for i in world.inventory
                   if world.items[i].get("weapon")), None)
    if not weapon:
        out("You strike at the hooded figure with bare hands. He laughs.")
        return True
    out(f"You swing your {world.items[weapon]['name']} at the figure. "
        "He counters, drawing a thin line of blood from your arm.")
    world.shadow_duel_rounds = getattr(world, 'shadow_duel_rounds', 0) + 1
    if world.shadow_duel_rounds >= 4:
        out("\nThe figure staggers and slips on his own cloak. Your blade "
            "finds his ribs. He sinks to the floor and is still. As he "
            "falls, his hood slips off — but somehow, you cannot see his "
            "face. The hood lies before you, dark as midnight.")
        room = world.rooms["land_of_shadow"]
        if "hooded_figure" in room["items"]:
            room["items"].remove("hooded_figure")
        room["items"].append("shadow_hood")
        world.shadow_defeated = True
    return True


def cmd_give_cloak(world, target):
    if world.location != "land_of_shadow":
        out("There is nobody here to give a cloak to.")
        return
    if "cloak" not in (target or "").lower():
        out("You can't give that.")
        return
    if "shadow_hood" in world.rooms["land_of_shadow"]["items"]:
        out("The figure is already defeated.")
        return
    out("You offer your cloak. The hooded figure, surprised by the "
        "kindness, lowers his weapon and accepts. He bows once, removes "
        "his hood, and vanishes — leaving the hood behind.")
    room = world.rooms["land_of_shadow"]
    if "hooded_figure" in room["items"]:
        room["items"].remove("hooded_figure")
    room["items"].append("shadow_hood")
    world.shadow_defeated = True


def cmd_step_into_mirror(world):
    if world.location == "mirror_room_e":
        world.location = "mirror_room_w"
        out("You step into the mirror. The world flickers. You emerge "
            "on the other side.")
        describe_room(world)
        return True
    if world.location == "mirror_room_w":
        world.location = "mirror_room_e"
        out("You step into the mirror. The world flickers. You emerge "
            "on the other side.")
        describe_room(world)
        return True
    out("There is no mirror here to step into.")
    return True


def cmd_break_mirror(world):
    if world.location not in ("mirror_room_e", "mirror_room_w"):
        out("There is no mirror here.")
        return
    if "mirror" not in world.rooms["mirror_room_e"].get("items", []):
        out("The mirror is already broken.")
        return
    out("You shatter the mirror in a cascade of silver. A single "
        "magical shard remains, glittering on the floor.")
    for r in ("mirror_room_e", "mirror_room_w"):
        if "mirror" in world.rooms[r]["items"]:
            world.rooms[r]["items"].remove("mirror")
    world.rooms[world.location]["items"].append("mirror_shard")
    # Mirror is now broken — passages through it close
    if "mirror_room_e" in world.rooms:
        world.rooms["mirror_room_e"]["mirror_broken"] = True
        world.rooms["mirror_room_w"]["mirror_broken"] = True


def cmd_wait(world):
    """WAIT/Z passes a turn. Used at the cliff for time-travel puzzle."""
    out("Time passes.")
    if world.location == "cliff":
        world.cliff_wait_count = getattr(world, 'cliff_wait_count', 0) + 1
        if world.cliff_wait_count == 3 and not getattr(world, 'rope_lowered_z3', False):
            out("\nThe man's grip is failing. He is going to fall!")
        if world.cliff_wait_count >= 5 and not getattr(world, 'rope_lowered_z3', False):
            out("\nWith a final scream the man falls past you into the "
                "darkness below. Something tumbles from his cloak — a "
                "small wooden chest — and lands on the beach.")
            world.rooms["cliff"]["items"].remove("hanging_man") \
                if "hanging_man" in world.rooms["cliff"]["items"] else None
            world.rooms["beach_z3"]["items"].append("chest_z3") \
                if "chest_z3" not in world.rooms["beach_z3"]["items"] else None
            world.cliff_resolved = True


def cmd_climb_rope(world):
    if world.location != "cliff":
        out("There is no rope to climb here.")
        return
    if "hanging_man" not in world.rooms["cliff"]["items"]:
        out("There is nothing here to climb.")
        return
    out("You grasp the rope and the hanging man pulls you up onto the "
        "cliff top. (You realise, on closer inspection, that the "
        "hanging man is YOU — from an earlier moment in time.)")
    world.location = "cliff_top"
    world.rope_lowered_z3 = True
    describe_room(world)


def royal_puzzle_init(world):
    """4x4 sliding-block grid.
       P = player. # = movable block. . = empty floor. X = exit tile.
       Blocks slide one space if the destination is empty. The player
       walks through empty floor freely, and pushes blocks into empty
       floor. The X tile cannot be slid onto. Win = step onto X.
    """
    if hasattr(world, 'royal_grid'):
        return
    world.royal_grid = [
        list("P.#."),
        list("##.."),
        list(".##."),
        list("..#X"),
    ]


def royal_render(world):
    royal_puzzle_init(world)
    out("\n    The puzzle floor:")
    for row in world.royal_grid:
        out("       " + " ".join(row))
    out("    P=you  #=block  .=floor  X=exit")


def royal_find(world, ch):
    for r, row in enumerate(world.royal_grid):
        for c, v in enumerate(row):
            if v == ch:
                return r, c
    return None


def cmd_push_block(world, direction):
    if world.location != "royal_puzzle":
        out("There is nothing here to push.")
        return
    royal_puzzle_init(world)
    direction = DIRECTIONS.get((direction or "").lower(), direction)
    if direction not in ("n", "s", "e", "w"):
        out("Push a block in which direction?")
        return
    dr, dc = {"n": (-1, 0), "s": (1, 0), "e": (0, 1), "w": (0, -1)}[direction]
    pr, pc = royal_find(world, "P")
    tr, tc = pr + dr, pc + dc
    grid = world.royal_grid

    def in_bounds(r, c): return 0 <= r < 4 and 0 <= c < 4

    if not in_bounds(tr, tc):
        out("That is the edge of the chamber.")
        return

    target = grid[tr][tc]
    if target == ".":
        # Player walks to the empty cell
        grid[pr][pc] = "."
        grid[tr][tc] = "P"
    elif target == "X":
        # Step onto the exit — win
        grid[pr][pc] = "."
        grid[tr][tc] = "P"
        royal_render(world)
        out("\nYou step onto the exit tile. With a grinding sound, a "
            "doorway opens in the eastern wall!")
        world.rooms["royal_puzzle"]["exits"]["e"] = "dungeon_masters_lair"
        return
    elif target == "#":
        # Try to push the block one further
        br, bc = tr + dr, tc + dc
        if not in_bounds(br, bc):
            out("The block has nowhere to slide.")
            return
        beyond = grid[br][bc]
        if beyond == "#":
            out("Another block is in the way.")
            return
        if beyond == "X":
            out("The block grinds against the exit and refuses to "
                "cover it.")
            return
        # Slide block, then step into vacated cell
        grid[br][bc] = "#"
        grid[tr][tc] = "P"
        grid[pr][pc] = "."
        out(f"You shove a block {direction.upper()} and step forward.")
    royal_render(world)


def cmd_save_woman(world):
    if world.location != "indecorous_room":
        out("There is nobody here to save.")
        return
    if "drowning_woman" not in world.rooms["indecorous_room"]["items"]:
        out("You have already saved her.")
        return
    if "rope" not in world.inventory:
        out("She is too far out. You'd need a rope.")
        return
    out("You hurl the rope to the woman. With great effort, you haul "
        "her out of the pool. Gasping her thanks, she presses a small "
        "crystal sphere into your hand and limps away.")
    world.rooms["indecorous_room"]["items"].remove("drowning_woman")
    world.inventory.append("vision_sphere")


# =====================================================================
#  MAINFRAME EXTRA INTERACTIONS  (break/throw/pour/gnome/etc.)
# =====================================================================
def cmd_break_stalactite(world):
    room = world.rooms["stalactite_room"]
    if "stalactite" not in room["items"]:
        out("There is nothing here to break.")
        return
    if "axe" not in world.inventory and "knife" not in world.inventory \
            and "sword" not in world.inventory:
        out("You have nothing capable of breaking the stalactite.")
        return
    room["items"].remove("stalactite")
    room["items"].append("stalactite_piece")
    out("With a sharp blow, you knock loose a fist-sized piece of "
        "quartz-veined stone. The rest of the stalactite stays put.")


def cmd_break_column(world):
    room = world.rooms["rotunda"]
    if "silver_column" not in room["items"]:
        out("There is nothing here to break.")
        return
    if "axe" not in world.inventory and "wrench" not in world.inventory:
        out("Without a tool, you cannot work the silver capital free.")
        return
    room["items"].remove("silver_column")
    room["items"].append("silver_capital")
    out("Working at the joint, you pry the silver capital off the "
        "marble column. The chamber's chord briefly turns sour.")


def cmd_throw(world, target):
    t = (target or "").lower()
    if not t:
        out("Throw what?")
        return
    if " at " in t:
        what, who = t.split(" at ", 1)
    elif " to " in t:
        what, who = t.split(" to ", 1)
    else:
        what, who = t, ""
    item_id = find_item(world, what, where="inv")
    if not item_id:
        out("You aren't carrying that.")
        return
    # Throw at cyclops (mainframe — sometimes works)
    if world.location == "cyclops_room" and world.cyclops_present \
            and "cyclops" in who:
        if item_id in ("lunch", "garlic"):
            world.inventory.remove(item_id)
            world.cyclops_present = False
            out(f"You toss the {world.items[item_id]['name']} to the "
                "cyclops. He catches it, eats it, settles into a "
                "satisfied stupor, and smashes through the western "
                "wall before falling asleep. A new passage west is "
                "open!")
            return
        out("The cyclops bats it aside with a snarl.")
        return
    # Throw at chasm
    if world.location == "east_of_chasm":
        out("You watch the object spiral down into darkness. It is "
            "not recovered.")
        world.inventory.remove(item_id)
        return
    # Default
    world.inventory.remove(item_id)
    world.rooms[world.location]["items"].append(item_id)
    out(f"You throw the {world.items[item_id]['name']}. It lands.")


def cmd_pour(world, target):
    t = (target or "").lower()
    bottle = world.items.get("bottle", {})
    if "water" not in t:
        out("Pour what?")
        return
    if "water" not in bottle.get("contents", []):
        out("Your bottle is empty.")
        return
    if world.location == "lava_room":
        bottle["contents"].remove("water")
        out("The water hisses into the lava channel. A small cloud of "
            "steam rises. The gnome looks impressed.")
        # Gnome rewards you
        if "magic_key" not in world.rooms["lava_room"]["items"]:
            world.rooms["lava_room"]["items"].append("magic_key")
            out("The gnome rummages in his coat and produces a small "
                "key, which he places on a rock for you.")
        return
    if world.location == "land_of_dead":
        bottle["contents"].remove("water")
        out("The water vanishes the moment it touches the floor. The "
            "spirits seem to draw closer for an instant.")
        return
    bottle["contents"].remove("water")
    out("The water spills out and soaks into the ground.")


# =====================================================================
#  DEATH AND RESURRECTION  (mainframe parity)
# =====================================================================
DEATH_MESSAGES = {
    "grue":      "Oh, no! You have walked into the slavering fangs of a "
                 "lurking grue!",
    "troll":     "The troll's axe finds its mark. You fall, bleeding, "
                 "to the floor.",
    "thief":     "The thief's stiletto slips between your ribs. You "
                 "feel a coldness, then nothing.",
    "cyclops":   "The cyclops, hungry and unimpressed, devours you in "
                 "two satisfying bites.",
    "dragon":    "The dragon exhales a torrent of flame. You are "
                 "reduced to a cheerful, person-shaped ember.",
    "fall":      "You plummet to the rocks below. The landing is "
                 "decisive.",
    "drown":     "The icy water closes over your head. Bubbles rise. "
                 "Then nothing.",
    "poison":    "The poison takes hold. You collapse, gasping, and "
                 "are still.",
    "wizard":    "The wizard's spell finds a vital organ. You expire.",
}


def die(world, cause="mystery"):
    if world.game_over:
        return
    msg = DEATH_MESSAGES.get(cause, "You have died.")
    print()
    out("    " + "-" * (COLS - 4))
    out(f"    {msg}")
    out("    " + "-" * (COLS - 4))
    world.death_count += 1

    # Permanent death after the 5th
    if world.death_count >= 5:
        out("\nYou have died for the fifth time. Even the gods have "
            "lost interest. Your adventure ends here.")
        cmd_score(world)
        world.game_over = True
        return

    # Scatter inventory at the death location (except wielded weapons)
    keepers = {"sword"}   # the elvish blade returns with you
    death_room = world.location
    dropped = []
    for item in list(world.inventory):
        if item in keepers:
            continue
        world.inventory.remove(item)
        world.rooms[death_room]["items"].append(item)
        dropped.append(item)

    # Score penalty (-10)
    world.score -= 10
    if world.score < 0:
        world.score = 0

    # Wake up in the forest
    world.location = "forest_path"
    world.dark_turns = 0
    # Re-light lantern if you have it and it has battery
    lantern = world.items.get("lantern", {})
    if "lantern" in world.inventory and lantern.get("battery", 0) > 0:
        lantern["lit"] = True

    deaths_left = 5 - world.death_count
    out(f"\nYou awake, somewhat shaken, in the forest. "
        f"({world.death_count} death(s), {deaths_left} to spare. "
        f"-10 points for the inconvenience.)")
    if dropped:
        out("Your possessions remain where you fell.")
    describe_room(world, force_full=True)


def grue_tick(world):
    """If you stay in a pitch-black room without light, a grue may eat you."""
    if not world.rooms[world.location].get("dark"):
        world.dark_turns = 0
        return
    if is_lit(world, world.location):
        world.dark_turns = 0
        return
    world.dark_turns += 1
    # First turn: just a warning (already shown by describe_room).
    # Increasing chance from turn 2 onwards.
    if world.dark_turns >= 2:
        chance = min(0.6, 0.2 * (world.dark_turns - 1))
        if random.random() < chance:
            die(world, "grue")


# =====================================================================
#  LANTERN BATTERY  (mainframe parity)
# =====================================================================
def lantern_tick(world):
    lantern = world.items.get("lantern", {})
    if not lantern.get("lit"):
        return
    battery = lantern.get("battery", 330)
    battery -= 1
    lantern["battery"] = battery
    warnings = {
        100: "Your lantern is getting dim.",
        50:  "Your lantern is getting dim. You'd best be quick.",
        20:  "Your lantern is dimming rapidly.",
        10:  "Your lantern flickers fitfully.",
        5:   "Your lantern gutters.",
    }
    if battery in warnings:
        out(f"\n*** {warnings[battery]} ***")
    if battery <= 0:
        lantern["lit"] = False
        lantern["battery"] = 0
        out("\n*** Your lantern has gone out. ***")
        # If we're in a dark room, the description redraws darkly
        if world.rooms[world.location].get("dark") and not \
                any(world.items.get(i, {}).get("lit")
                    for i in world.inventory + world.rooms[world.location]["items"]
                    if i != "lantern"):
            out("You are in darkness. The grues stir.")


# =====================================================================
#  SWORD GLOW  (mainframe parity)
# =====================================================================
def foe_locations(world):
    """Return mapping room_id -> 'foe' for currently active foes."""
    foes = {}
    if world.troll_alive:
        foes["troll_room"] = "troll"
    if world.thief_alive:
        foes["thief_hideout"] = "thief"
    if world.cyclops_present:
        foes["cyclops_room"] = "cyclops"
    if not getattr(world, 'dragon_dead', False):
        foes["dragon_lair"] = "dragon"
    if "hooded_figure" in world.rooms.get("land_of_shadow", {}).get("items", []):
        foes["land_of_shadow"] = "hooded figure"
    if getattr(world, 'wizard_active', False) and not \
            getattr(world, 'wizard_neutralised', False):
        # wizard is roaming his domain
        for r in WIZARD_ROOMS:
            foes[r] = "wizard"
    return foes


def sword_glow_tick(world):
    if "sword" not in world.inventory:
        world.sword_glow_state = "none"
        return
    foes = foe_locations(world)
    here = world.location
    state = "none"
    foe_here = foes.get(here)
    if foe_here:
        state = "bright"
    else:
        exits = world.rooms[here].get("exits", {})
        for nbr in exits.values():
            if foes.get(nbr):
                state = "faint"
                break
    prev = getattr(world, 'sword_glow_state', 'none')
    world.sword_glow_state = state
    if state != prev:
        if state == "bright":
            out("\nYour sword is glowing with a fierce blue light!")
        elif state == "faint":
            out("\nYour sword has begun to glow faintly.")
        elif prev != "none":
            out("\nThe glow of your sword fades.")


# =====================================================================
#  BAT  (mainframe parity)
# =====================================================================
MINE_ROOMS = ("squeaky_room", "shaft_room", "smelly_room",
              "coal_mine_1", "coal_mine_2", "ladder_top",
              "ladder_bottom", "dead_end_b", "machine_room",
              "drafty_room", "slide_room")


def bat_check(world, previous_room):
    """If the player has just entered the bat room without garlic,
    the vampire bat grabs them and dumps them in a random mine room."""
    if world.location != "bat_room":
        return
    if previous_room == "bat_room":
        return
    if "garlic" in world.inventory:
        out("The bat hisses and recoils from the scent of garlic, "
            "retreating to a corner of the ceiling.")
        return
    target = random.choice(MINE_ROOMS)
    out("\nIn the blink of an eye, the bat is upon you! It snatches "
        "you up in leathery wings and flies off through a dark "
        "passage. After a dizzying flight you are unceremoniously "
        "dropped.")
    world.location = target
    describe_room(world)


# =====================================================================
#  EGG / CANARY / BAUBLE CHAIN  (mainframe parity)
# =====================================================================
FOREST_ROOMS = {"forest_path", "forest_clearing", "forest_east",
                "forest_south", "tree_top", "clearing_east"}


def cmd_open_egg(world):
    egg = world.items["egg"]
    if not egg.get("closed"):
        out("The egg is already open.")
        return
    # Opening with bare hands is fiddly but works
    out("The egg is delicate but yields to careful fingertips. Inside, "
        "nestled in a velvet-lined cavity, you find a small clockwork "
        "canary made of gold.")
    egg["closed"] = False


def cmd_break_egg(world):
    """Attacking/breaking the egg destroys it and the canary inside."""
    egg = world.items["egg"]
    if "egg" not in world.inventory and \
            "egg" not in world.rooms[world.location]["items"]:
        out("There is no egg here.")
        return
    if egg.get("closed"):
        out("With a sickening crunch you crush the egg. The clockwork "
            "canary inside lies broken among the shards.")
        # Replace egg with broken_egg, no canary
        if "egg" in world.inventory:
            world.inventory.remove("egg")
            world.inventory.append("broken_egg")
        else:
            room = world.rooms[world.location]
            room["items"].remove("egg")
            room["items"].append("broken_egg")
        # Adjust score: lose the higher find_pts, keep the lower
        world.score -= 3   # net of 5 → 2
    else:
        out("The egg is already open. Breaking it now seems pointless.")


def cmd_wind(world, target):
    target_id = find_item(world, target or "", where="inv")
    if not target_id:
        out("You aren't carrying that.")
        return
    if target_id != "canary":
        out("You can't wind that.")
        return
    out("The golden canary trills a delicate, complex song.")
    if world.location == "aviary":
        nest = world.items["songbirds_nest"]
        if "bauble" not in nest.get("contents", []):
            nest.setdefault("contents", []).append("bauble")
        out("\nA wild songbird descends from the rafters, listens with "
            "her head cocked, then answers with a song of her own. She "
            "darts to her nest, drops a small bright object inside, "
            "and is gone.")
    elif world.location in FOREST_ROOMS:
        out("\nA songbird calls back somewhere among the trees, but you "
            "cannot see her. Perhaps you need to find her home.")
    else:
        out("Nothing else happens. Perhaps the song needs an audience.")


# =====================================================================
#  DESCRIPTION MODES + AGAIN
# =====================================================================
def cmd_set_mode(world, mode):
    world.description_mode = mode
    out({"verbose":    "MAXIMUM verbosity: every room described in full.",
         "brief":      "BRIEF mode: full descriptions only on first visit.",
         "superbrief": "SUPERBRIEF mode: only room names from now on.",
        }[mode])


# =====================================================================
#  ENDGAME MECHANICS
# =====================================================================
def cmd_open_bronze_door(world):
    if world.location != "endgame_entrance":
        out("There is no bronze door here.")
        return
    if "amulet_of_zork" not in world.inventory:
        out("The bronze door is sealed. The Amulet would open it.")
        return
    out("The Amulet glows. The bronze door swings silently open, "
        "revealing a long hall beyond.")
    world.rooms["endgame_entrance"]["exits"]["e"] = "implementers_hall"
    world.endgame_door_open = True


def cmd_free_bird(world):
    if world.location != "trial_mercy":
        out("There is nothing to free here.")
        return
    if "trapped_bird" not in world.rooms["trial_mercy"]["items"]:
        out("The bird is already free.")
        return
    if world.player_size == "huge":
        out("The stone is no match for your enormous size. You lift "
            "it easily.")
    else:
        out("Straining, you manage to shift the stone. The bird darts "
            "free, circles you once in gratitude, and perches on your "
            "shoulder.")
    world.rooms["trial_mercy"]["items"].remove("trapped_bird")
    world.rooms["trial_mercy"]["items"].append("freed_bird")
    world.rooms["trial_mercy"]["exits"]["n"] = "trial_mastery"
    out("A north passage opens.")


def cmd_say_endgame(world, words):
    w = (words or "").lower().strip()
    if world.location == "trial_wisdom":
        if w in ("frobizz", "frob", "frobiz"):
            world.rooms["trial_wisdom"]["exits"]["e"] = "trial_mercy"
            out("The voice rumbles: 'Pass.' The east passage opens.")
            return True
        out("The voice booms: 'That is not the word.'")
        return True
    if world.location == "trial_mastery":
        if w in ("master", "the master", "dungeon master",
                 "master of the dungeon"):
            world.rooms["trial_mastery"]["exits"]["e"] = "inner_sanctum"
            out("The carved phrase glows briefly. 'You are.' The east "
                "wall slides aside.")
            return True
        out("The chamber stays silent. The carved phrase awaits an "
            "answer.")
        return True
    return False


def endgame_check_win(world):
    if world.location == "masters_throne" and not getattr(world, 'won', False):
        world.won = True
        world.score += 50  # winning bonus
        print()
        print("*" * COLS)
        out("You sit upon the stone throne. The chamber seems to fit "
            "you. Across the dungeon, every torch flickers in tribute. "
            "You are now the Master of the Dungeon.")
        print("*" * COLS)
        cmd_score(world)
        out("\nThank you for playing ZORK — full mainframe Endgame "
            "complete.")
        world.game_over = True


# =====================================================================
#  THIEF BEHAVIOUR
# =====================================================================
def thief_tick(world):
    if not world.thief_alive:
        return
    world.thief_moves_since += 1
    # Random chance the thief slips in and steals
    if world.thief_moves_since >= 8 and random.random() < 0.25:
        # Find a treasure in inventory
        treasures = [i for i in world.inventory
                     if world.items[i].get("treasure")]
        if treasures:
            stolen = random.choice(treasures)
            world.inventory.remove(stolen)
            world.thief_loot.append(stolen)
            out(f"\n*** A shadowy figure brushes past you! When you "
                f"check, your {world.items[stolen]['name']} is gone! ***")
            world.thief_moves_since = 0


# =====================================================================
#  SYSTEM COMMANDS
# =====================================================================
def cmd_help():
    out("\nCOMMANDS")
    out("--------")
    out("Movement:   N S E W U D NE NW SE SW; GO, ENTER, CLIMB, WAIT")
    out("World:      LOOK, EXAMINE, INVENTORY (I), SCORE")
    out("Manipulate: TAKE [ALL], DROP, OPEN, CLOSE, READ, MOVE, PUSH,")
    out("            PUT <x> IN <y>, DIG, TIE ROPE TO RAILING, BREAK")
    out("Light:      LIGHT LANTERN, EXTINGUISH LANTERN, LIGHT CANDLES")
    out("Combat:     ATTACK <foe> WITH <weapon>; GIVE <thing> TO <foe>")
    out("Boat/Air:   INFLATE BOAT, LAUNCH, LAND; INFLATE BALLOON,")
    out("            BOARD BALLOON, UP/DOWN, EAST to disembark")
    out("Magic:      SAY <word>, CAST <spell>, WAVE <thing>, RING BELL")
    out("Z2/Z3:      PUSH BLOCK <dir>, STEP INTO MIRROR, CLIMB ROPE,")
    out("            FREE BIRD, LEAD DRAGON, FEED <foe>, EAT <cake>")
    out("Egg:        OPEN EGG, TAKE CANARY, WIND CANARY (in forest)")
    out("Modes:      BRIEF, VERBOSE, SUPERBRIEF; AGAIN (or G) to repeat")
    out("System:     SAVE, RESTORE, SCORE, QUIT, HELP")


def cmd_score(world):
    out(f"Your score is {world.score} (out of {MAX_SCORE}) "
        f"in {world.moves} moves.")
    # Rank (mainframe-style thresholds)
    if world.score >= 600:
        rank = "Master of the Dungeon"
    elif world.score >= 500:
        rank = "Wizard"
    elif world.score >= 400:
        rank = "Master Adventurer"
    elif world.score >= 300:
        rank = "Adventurer"
    elif world.score >= 200:
        rank = "Junior Adventurer"
    elif world.score >= 100:
        rank = "Novice"
    elif world.score >= 50:
        rank = "Amateur Adventurer"
    else:
        rank = "Beginner"
    out(f"This gives you a rank of: {rank}.")


def cmd_save(world):
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(world.to_json(), f)
        out(f"Game saved to {SAVE_FILE}.")
    except OSError as e:
        out(f"Could not save: {e}")


def cmd_restore(world):
    try:
        with open(SAVE_FILE) as f:
            data = json.load(f)
        world.load_json(data)
        out("Game restored.")
        describe_room(world)
    except FileNotFoundError:
        out("No saved game found.")
    except (OSError, json.JSONDecodeError) as e:
        out(f"Could not restore: {e}")


# =====================================================================
#  PARSER
# =====================================================================
def strip_articles(text):
    for noise in ("the ", "a ", "an ", "at ", "to "):
        if text.startswith(noise):
            text = text[len(noise):]
    return text


def parse(world, raw):
    raw = raw.strip().lower()
    if not raw:
        return
    # Remember command for AGAIN — but don't overwrite when AGAIN replays
    if raw not in ("g", "again"):
        world.last_command = raw
    if raw in DIRECTIONS:
        cmd_go(world, raw)
        return

    parts = raw.split()
    verb = parts[0]
    rest = strip_articles(" ".join(parts[1:]))

    # ATTACK / KILL with weapon
    if verb in ("attack", "kill", "hit", "fight", "slay", "stab"):
        if " with " in rest:
            target, weapon = rest.split(" with ", 1)
        else:
            target, weapon = rest, None
        cmd_attack(world, target, weapon)
        return

    if verb in ("go", "walk", "run", "head"):
        cmd_go(world, rest)
        return
    if verb in ("look", "l"):
        cmd_look(world)
        return
    if verb in ("inventory", "i", "inv"):
        cmd_inventory(world)
        return
    if verb in ("take", "get", "grab", "pick"):
        if rest.startswith("up "):
            rest = rest[3:]
        cmd_take(world, rest)
        return
    if verb in ("drop",):
        cmd_drop(world, rest)
        return
    if verb == "put" or (verb == "place"):
        if " in " in rest:
            what, where = rest.split(" in ", 1)
            cmd_put(world, what, where)
            return
        if " on " in rest:
            what, where = rest.split(" on ", 1)
            cmd_put(world, what, where)
            return
        out("Put what in what?")
        return
    if verb in ("examine", "x", "inspect", "describe"):
        cmd_examine(world, rest)
        return
    if verb in ("open",):
        cmd_open(world, rest)
        return
    if verb in ("close", "shut"):
        cmd_close(world, rest)
        return
    if verb in ("read",):
        cmd_read(world, rest)
        return
    if verb in ("light", "ignite"):
        cmd_light(world, rest or "lantern")
        return
    if verb in ("extinguish", "douse"):
        cmd_unlight(world, rest or "lantern")
        return
    if verb in ("turn",):
        if rest.startswith("on "):
            cmd_light(world, rest[3:])
            return
        if rest.startswith("off "):
            cmd_unlight(world, rest[4:])
            return
        if "switch" in rest or "machine" in rest:
            cmd_turn_machine(world)
            return
        out("Turn what on or off?")
        return
    if verb in ("move", "shove"):
        cmd_move(world, rest)
        return
    if verb in ("push", "press", "depress"):
        if "block" in rest or world.location == "royal_puzzle":
            # extract direction from rest (e.g., "block north", "north", "block n")
            direction = rest.replace("block", "").strip()
            cmd_push_block(world, direction)
            return
        if "menhir" in rest or world.location == "menhir_room":
            cmd_push_menhir(world)
            return
        cmd_push(world, rest)
        return
    if verb in ("lead",):
        cmd_lead(world, rest)
        return
    if verb in ("cast",):
        spell = rest
        target = None
        if " on " in rest:
            spell, target = rest.split(" on ", 1)
        cmd_cast(world, spell, target)
        return
    if verb in ("feed", "give", "offer"):
        if " to " in rest:
            what, who = rest.split(" to ", 1)
        else:
            what, who = rest, ""
        if "cloak" in what and world.location == "land_of_shadow":
            cmd_give_cloak(world, what)
            return
        if "unicorn" in who or world.location == "princess_room":
            cmd_free_unicorn(world)
            return
        out("Nothing happens.")
        return
    if verb in ("free", "release", "lift", "rescue"):
        if world.location == "trial_mercy" or "bird" in rest or "stone" in rest:
            cmd_free_bird(world)
            return
        out("There is nothing to free here.")
        return
    if verb in ("board", "mount"):
        if "balloon" in rest:
            cmd_board_balloon(world)
            return
        if "boat" in rest and world.boat_inflated:
            world.in_boat = True
            out("You step into the boat.")
            return
        out("There is nothing here to board.")
        return
    if verb in ("wait", "z"):
        cmd_wait(world)
        return
    if verb in ("step",):
        if "mirror" in rest or "into mirror" in rest or "through mirror" in rest:
            cmd_step_into_mirror(world)
            return
        cmd_go(world, "n")
        return
    if verb in ("break", "smash", "shatter"):
        if "mirror" in rest:
            cmd_break_mirror(world)
            return
        if "egg" in rest:
            cmd_break_egg(world)
            return
        if "stalactite" in rest and world.location == "stalactite_room":
            cmd_break_stalactite(world)
            return
        if "column" in rest and world.location == "rotunda":
            cmd_break_column(world)
            return
        if "glass" in rest and world.location.startswith("glass_maze"):
            out("You smash a panel of glass. The maze rings like a bell. "
                "Nothing changes — these walls are tougher than they look.")
            return
        out("You can't break that.")
        return
    if verb in ("wind",):
        cmd_wind(world, rest or "canary")
        return
    if verb in ("brief", "verbose", "superbrief"):
        cmd_set_mode(world, verb)
        return
    if verb in ("hello", "hi"):
        if "sailor" in rest:
            out("Nothing happens here.")
            return
        out("Hello.")
        return
    if verb in ("diagnose", "health"):
        deaths = world.death_count
        if deaths == 0:
            out("You are in perfect health.")
        elif deaths < 3:
            out(f"You are reasonably hale, though you have died "
                f"{deaths} time(s).")
        else:
            out(f"You are wearing thin. {deaths} deaths — and only "
                f"{5 - deaths} more allowed.")
        return
    if verb in ("throw", "toss", "hurl", "chuck"):
        cmd_throw(world, rest)
        return
    if verb in ("pour", "spill", "empty"):
        cmd_pour(world, rest)
        return
    if verb in ("xyzzy", "plugh", "fee", "fie", "foe"):
        out("A hollow voice says, 'Fool.'")
        return
    if verb in ("again", "g"):
        if not world.last_command or world.last_command in ("g", "again"):
            out("There is nothing to repeat.")
            return
        out(f"(repeating: {world.last_command})")
        parse(world, world.last_command)
        return
    if verb in ("save", "rescue", "pull"):
        if "woman" in (rest or "") or world.location == "indecorous_room":
            cmd_save_woman(world)
            return
        if verb == "save" and not rest:
            cmd_save(world)
            return
        out("You can't save that.")
        return
    if verb in ("climb",):
        if "rope" in rest and world.location == "cliff":
            cmd_climb_rope(world)
            return
        if rest in ("up", "tree", "up tree", ""):
            cmd_go(world, "u")
        elif rest in ("down",):
            cmd_go(world, "d")
        else:
            cmd_go(world, "u")
        return
    if verb in ("enter",):
        if rest in ("boat", "raft"):
            if world.boat_inflated:
                out("You climb into the boat.")
                world.in_boat = True
            else:
                out("There is no boat here to enter.")
            return
        cmd_go(world, "e")
        return
    if verb in ("wave",):
        cmd_wave(world, rest)
        return
    if verb in ("inflate", "blow"):
        if "balloon" in rest:
            cmd_inflate_balloon(world)
            return
        cmd_inflate(world, rest)
        return
    if verb in ("launch",):
        cmd_launch(world)
        return
    if verb in ("land", "disembark"):
        cmd_land(world, rest)
        return
    if verb in ("tie",):
        if " to " in rest:
            what, where = rest.split(" to ", 1)
            cmd_tie(world, what, where)
        else:
            cmd_tie(world, rest, None)
        return
    if verb in ("ring",):
        cmd_ring(world, rest)
        return
    if verb in ("say", "speak", "shout", "yell"):
        if cmd_say_endgame(world, rest):
            return
        if cmd_say_zorkii(world, rest):
            return
        cmd_say(world, rest)
        return
    if verb in ("dig",):
        cmd_dig(world, rest)
        return
    if verb in ("eat",):
        item_id = find_item(world, rest, where="inv")
        if item_id in ("cake_blue", "cake_red", "cake_green", "cake_orange"):
            cmd_eat_cake(world, item_id)
            return
        if item_id and item_id in ("lunch", "garlic", "granola_bar"):
            world.inventory.remove(item_id)
            if item_id == "granola_bar":
                out("Stale, but it'll do. (Tastes faintly of mainframe.)")
            else:
                out("Thank you, that was delicious.")
            return
        out("You can't eat that.")
        return
    if verb in ("drink",):
        if "water" in (rest or ""):
            bottle = world.items.get("bottle", {})
            if "water" in bottle.get("contents", []):
                bottle["contents"].remove("water")
                out("It's a glass of water. Refreshing.")
                return
        out("There is nothing to drink.")
        return
    if verb in ("save",):
        cmd_save(world)
        return
    if verb in ("restore", "load"):
        cmd_restore(world)
        return
    if verb in ("score",):
        cmd_score(world)
        return
    if verb in ("help", "?"):
        cmd_help()
        return
    if verb in ("quit", "q", "exit", "bye"):
        cmd_score(world)
        out("Thanks for playing ZORK.")
        world.game_over = True
        return

    out("I don't understand that.")


# =====================================================================
#  MAIN
# =====================================================================
def main():
    random.seed()
    title()
    world = World()
    describe_room(world)
    while not world.game_over:
        try:
            raw = input("\n> ")
        except (EOFError, KeyboardInterrupt):
            print()
            out("Thanks for playing.")
            return
        parse(world, raw)
        world.moves += 1
        thief_tick(world)
        wizard_tick(world)
        lantern_tick(world)
        sword_glow_tick(world)
        grue_tick(world)
        endgame_check_win(world)


def turn(state_json: dict | None, command: str) -> dict:
    """One turn for the web API. state_json=None starts a new game."""
    world = World()
    if state_json:
        world.load_json(state_json)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        if state_json is None:
            title()
            describe_room(world)
        else:
            parse(world, command)
            world.moves += 1
            thief_tick(world)
            wizard_tick(world)
            lantern_tick(world)
            sword_glow_tick(world)
            grue_tick(world)
            endgame_check_win(world)

    return {
        "state": world.to_json(),
        "output": buf.getvalue(),
        "game_over": world.game_over,
        "score": world.score,
        "moves": world.moves,
    }


if __name__ == "__main__":
    main()
