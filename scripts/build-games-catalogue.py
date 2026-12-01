#!/usr/bin/env python3
"""Build the VYRA GAME CATALOGUE (vyra-branding/store/games-catalogue.json).

Source of truth: the Flathub appstream collection (/tmp/flathub-games-clean.json),
already filtered to open-source, non-tool games. Every entry is a Flathub
Flatpak by default (the owner's install rule: Flatpak / instant install).

Structure (owner, 2026-11-30): same as the app store catalogue — 10 categories,
12 games each, 120 games total, top 10 in each category starred (100 starred)
with the special star + trust certificate + featured status. The other 2 per
category get ratings + a comment section only. Ratings/comments are
placeholders (null / empty) until real Store data exists.

Rules enforced here (not in the JSON):
- Fully playable out of the box only. Engines that need commercial game data
  (OpenMW, GZDoom, OpenRCT2, CorsixTH, VCMI, fheroes2, ioquake3, Dhewm 3,
  Yamagi Quake II, DevilutionX, Crispy/Chocolate Doom, Quakespasm, etc.) are
  EXCLUDED, even though some sit in the app store's Games category.
- No launchers, frontends, mod tools, database tools, or online-service
  clients. No proprietary or non-commercial (NC/ND) licences. No duplicate
  clients of the same game (FreeCiv Qt only, SRB2Kart only).
- One entry per game (name dedupe already done upstream).
"""
import json
import re
import html
import sys

CLEAN = "/tmp/flathub-games-clean.json"
OUT = "/home/hatch/workspace/vyra-os/Vyra-Foundation/vyra-branding/store/games-catalogue.json"

CATEGORIES = [
    "Action & Arcade",
    "Adventure",
    "Strategy",
    "Role-Playing",
    "Simulation",
    "Racing & Sports",
    "Puzzle & Logic",
    "Shooters",
    "Platformers",
    "Board, Card & Family",
]

# --- Exclusions: engines needing commercial data, tools, duplicates, content ---
EXCLUDE_IDS = {
    # engines needing commercial game data
    "org.openmw.OpenMW", "org.zdoom.UZDoom", "org.zdoom.GZDoom",
    "org.ioquake3.ioquake3", "org.dhewm3.Dhewm3", "org.yamagi.YamagiQ2",
    "io.github.fabiangreffrath.Doom", "org.chocolate_doom.ChocolateDoom",
    "net.sourceforge.quakespasm.Quakespasm", "net.sourceforge.uhexen2.uhexen2",
    "io.github.RobertBeckebans.RBDOOM-3-BFG", "io.github.RobertBeckebans.RBDoom3BFG-GL",
    "io.github.maddecoder.Classic-RBDOOM-3-BFG", "com.github.iortcw.iortcw",
    "com.qzandronum.Q-Zandronum", "net.dengine.Doomsday",
    "org.openjkdf2.OpenJKDF2", "io.github.theforceengine.tfe",
    "info.exult.exult", "io.sourceforge.clonekeenplus",
    "eu.vcmi.VCMI", "io.github.ihhub.Fheroes2",
    "org.diasurgical.DevilutionX", "io.openrct2.OpenRCT2",
    "com.corsixth.corsixth",
    # non-open licences that slipped the upstream filter
    "net.warsow.Warsow",  # CC-BY-ND-4.0
    # launchers / frontends / mod tools / database tools / service clients
    "io.github.Youda008.DoomRunner", "io.github.everestapi.Olympus",
    "io.github.randovania.Randovania", "page.codeberg.JakobDev.jdMrpackInstaller",
    "io.github.twanvl.MagicSetEditor2", "org.pegasus_frontend.Pegasus",
    "io.github.sharkwouter.Minigalaxy", "io.github.TeamWheelWizard.WheelWizard",
    "dev.j7126.combat_tracker", "net.gpro.gproapp",
    "eu.fortysixandtwo.chessclock", "com.spacestation14.Launcher",
    "io.github.benini.scid", "io.github.whelanh.scidCommunity",
    "net.sourceforge.scidvspc.scidvspc", "net.sourceforge.Chessx",
    "org.chessmd.chessmd",
    # mixed / ambiguous licence
    "io.github.daid.EmptyEpsilon",
    # content: keep the catalogue family-friendly
    "sh.fhs.ksre",
    # duplicates (keep one client each)
    "org.srb2.SRB2Kart-Saturn", "org.freeciv.gtk322", "org.freeciv.gtk4",
    "org.freeciv.sdl2", "com.voxdsp.TuxPusherAF", "com.tuxpusher.TuxPusherAF",
    # tiny kids shovelware (real games, but the Board/Family category is full
    # of stronger titles; kept out rather than listed)
    "com.voxdsp.CubeShooter", "com.voxdsp.TuxFishing", "com.voxdsp.TuxScape",
    "com.voxdsp.TuxScape2", "com.voxdsp.TuxVsDragon", "com.voxdsp.Tuxocide",
    "com.voxdsp.TuxPusher", "com.voxdsp.AstroImpact", "com.voxdsp.Spaceminer",
    "com.voxdsp.VoxelPaint", "com.voxdsp.VoxelPaintPro",
    # tools, not games
    "xyz.aguno.CubeTimer", "io.github.garglk.Gargoyle",
    # engines / players that need other games' data (fully-playable rule)
    "net.odamex.Odamex", "org.easyrpg.player", "com.infochunk.OpenMadoola",
    "io.github.snesrev.Zelda3", "org.gemrb.gemrb",
    "org.scummvm.ScummVM", "io.itch.amcsquad.amcsquad",
    "io.github.doukutsu_rs.doukutsu-rs",
    # game tools, not games
    "net.nogasgofast.adventure_wrench",
}

# Pattern exclusions for tool-ish entries (matched against id + name + summary).
# Launchers, mod/addon managers, streaming clients, editors, database tools,
# solvers/trainers/timers and other utilities are not games.
EXCLUDE_PATTERNS = [
    r"launcher", r"mod manager", r"addon manager", r"modpack",
    r"remote play", r"geforce now", r"xcloud", r"stream.*games",
    r"level editor", r"map editor", r"save editor", r"resource editor",
    r"tilemap", r"seed finder", r"field editor",
    r"database", r"fitting assistant", r"asset manager", r"market connector",
    r"solver", r"timing trainer", r"chess clock", r"timer",
    r"collection of homestuck", r"gameplay overhaul mod",
    r"piano", r"minecraft.*launcher", r"epic games store",
    r"client for", r"gog client",
]

# --- Manual category assignments for well-known titles (by id) ---
MANUAL = {
    # anchors carried over from the app store's Games category
    "com.play0ad.zeroad": "Strategy",
    "org.wesnoth.Wesnoth": "Strategy",
    "org.openttd.OpenTTD": "Simulation",
    "org.luanti.luanti": "Simulation",
    "io.github.endless_sky.endless_sky": "Adventure",
    "net.supertuxkart.SuperTuxKart": "Racing & Sports",
    # platformers
    "org.supertuxproject.SuperTux": "Platformers",
    "io.github.retux_game.retux": "Platformers",
    "io.github.divverent.aaaaxy": "Platformers",
    "uk.co.parallelrealities.games.edgar": "Platformers",
    "com.djoffe.gnukem": "Platformers",
    "io.github.hugomg.xjump-sdl": "Platformers",
    "io.gitlab.LibreGames.jumpnbump": "Platformers",
    "io.github.jotd666.gods-deluxe": "Platformers",
    "io.github.dtsudo.TuxPlanetSpeedrunAnyPercent": "Platformers",
    "com.coeck_studios.Dinonuggys-Journey": "Platformers",
    "io.gitlab.jazztickets.irrlamb": "Platformers",
    "tw.ddnet.DDNet": "Platformers",
    "io.gitlab.ballz.Ballz": "Platformers",
    "org.hikounomizu.HikouNoMizu": "Platformers",
    # shooters (manual overrides where AppStream says ActionGame)
    "org.xonotic.Xonotic": "Shooters",
    "org.bzflag.BZFlag": "Shooters",
    "com.abagames.rRootage": "Shooters",
    "org.taisei_project.Taisei": "Shooters",
    "com.github.Xenoveritas.abuse": "Shooters",
    "io.github.lavenderdotpet.LibreQuake": "Shooters",
    # racing & sports
    "net.sourceforge.torcs": "Racing & Sports",
    "io.sourceforge.trigger_rally.TriggerRally": "Racing & Sports",
    "org.tuxfamily.StuntRally": "Racing & Sports",
    "org.srb2.SRB2Kart": "Racing & Sports",
    "org.kartkrew.RingRacers": "Racing & Sports",
    "net.sourceforge.ExtremeTuxRacer": "Racing & Sports",
    "org.gnome.HexGL": "Racing & Sports",
    "com.github.juzzlin.DustRacing2D": "Racing & Sports",
    "com.agateau.PixelWheels": "Racing & Sports",
    "io.github.trackballs.Trackballs": "Racing & Sports",
    "org.tuxfamily.XMoto": "Racing & Sports",
    # adventure / space
    "org.naev.Naev": "Adventure",
    "net.pioneerspacesim.Pioneer": "Adventure",
    "space.oolite.Oolite": "Adventure",
    "io.github.naikari.Naikari": "Adventure",
    # role-playing
    "net.veloren.veloren": "Role-Playing",
    "com.shatteredpixel.shatteredpixeldungeon": "Role-Playing",
    "org.develz.Crawl": "Role-Playing",
    "org.cataclysmdda.CataclysmDDA": "Role-Playing",
    "com.github.tmewett.BrogueCE": "Role-Playing",
    "io.github.msx80.DoorsOfDoomOmicron": "Role-Playing",
    "io.github.mlm_games.cavern-cravers": "Role-Playing",
    # adventure (fills the 12th Adventure slot)
    "com.locomalito.abbayedesmorts": "Adventure",
    # strategy
    "org.freeorion.FreeOrion": "Strategy",
    "net.wz2100.wz2100": "Strategy",
    "com.github.Anuken.Mindustry": "Strategy",
    "org.widelands.Widelands": "Strategy",
    "org.megaglest.MegaGlest": "Strategy",
    "info.colobot.Colobot": "Strategy",
    "net.openra.OpenRA": "Strategy",
    "org.freeciv.qt": "Strategy",
    "org.freecol.FreeCol": "Strategy",
    "net.sourceforge.DuneLegacy": "Strategy",
    "org.raceintospace.Raceintospace": "Strategy",
    "com.remnantsoftheprecursors.ROTP": "Strategy",
    "de.sesu8642.feudaltactics": "Strategy",
    "in.p1x.TanksOfFreedom": "Strategy",
    "net.zdechov.app.C-evo": "Strategy",
    "net.zdechov.app.xTactics": "Strategy",
    "org.asc_hq.ASC": "Strategy",
    "io.github.tomluchowski.OpenDungeonsPlus": "Strategy",
    "io.github.paulwedeck.settlers-remake": "Strategy",
    "org.kde.kjumpingcube": "Strategy",
    "com.chroniclogic.Zatikon": "Strategy",
    # simulation
    "org.flightgear.FlightGear": "Simulation",
    "com.simutrans.Simutrans": "Simulation",
    "io.github.lincity_ng.lincity-ng": "Simulation",
    "com.donhopkins.Micropolis": "Simulation",
    "com.revolutionarygamesstudio.ThriveLauncher": "Simulation",
    "uk.co.powdertoy.tpt": "Simulation",
    "com.github.jms55.Sandbox": "Simulation",
    "io.github.smcameron.space-nerds-in-space": "Simulation",
    "page.codeberg.outfly.outfly": "Simulation",
    # action & arcade
    "org.neverball.Neverball": "Action & Arcade",
    "com.teeworlds.Teeworlds": "Action & Arcade",
    "net.sourceforge.atanks": "Action & Arcade",
    "net.sourceforge.btanks": "Action & Arcade",
    "org.gna.Warmux": "Action & Arcade",
    "net.goatattack.goatattack": "Action & Arcade",
    "org.armagetronad.ArmagetronAdvanced": "Action & Arcade",
    "io.github.pr_starfighter.starfighter": "Action & Arcade",
    "io.github.cortex_command_community.Cortex-Command-Community-Project": "Action & Arcade",
    "net.sourceforge.OpenLieroX": "Action & Arcade",
    "com.github.ryanakca.slingshot": "Action & Arcade",
    "io.github.mlm_games.plutonic": "Action & Arcade",
    "io.github.chimi70.cosmic-expansion": "Action & Arcade",
    "io.github.denzilferreira.asteroid_shooter": "Action & Arcade",
    "eu.usdx.UltraStarDeluxe": "Action & Arcade",
    "com.abagames.noiz2sa": "Action & Arcade",
    "com.github.k4zmu2a.spacecadetpinball": "Action & Arcade",
    "io.github.elasota.aerofoil": "Action & Arcade",
    # board, card & family
    "org.gnome.Chess": "Board, Card & Family",
    "org.kde.knights": "Board, Card & Family",
    "org.gnome.Aisleriot": "Board, Card & Family",
    "org.gnome.gitlab.wwarner.Solitaire": "Board, Card & Family",
    "org.kde.kpat": "Board, Card & Family",
    "io.sourceforge.pysolfc.PySolFC": "Board, Card & Family",
    "org.gnome.Mahjongg": "Board, Card & Family",
    "org.kde.kmahjongg": "Board, Card & Family",
    "org.kde.kshisen": "Board, Card & Family",
    "net.tabletopclub.TabletopClub": "Board, Card & Family",
    "org.hnefatafl.hnefatafl_client": "Board, Card & Family",
    "io.github.alamahant.Pawns": "Board, Card & Family",
    "net.zgcoder.skycheckers": "Board, Card & Family",
    "io.github.dtsudo.ChessCompStompWithHacks": "Board, Card & Family",
    "io.github.dtsudo.SymbiosisChess": "Board, Card & Family",
    "com.github.sakya.corechess": "Board, Card & Family",
    "com.slugchess.SlugChess": "Board, Card & Family",
    "org.sugarlabs.Chess": "Board, Card & Family",
    "org.gnome.Tali": "Board, Card & Family",
    "eu.planete_kraus.Tarot": "Board, Card & Family",
    "io.github.mimoguz.TriPeaks-GDX": "Board, Card & Family",
    "io.github.diegoivan.GaticTacToe": "Board, Card & Family",
    "io.github.nokse22.ultimate-tic-tac-toe": "Board, Card & Family",
    "com.github.appadeia.Taigo": "Board, Card & Family",
    # puzzle & logic
    "uk.org.greenend.chiark.sgtatham.puzzles": "Puzzle & Logic",
    "org.gnome.Taquin": "Puzzle & Logic",
    "org.gottcode.Connectagram": "Puzzle & Logic",
    "org.gottcode.Tanglet": "Puzzle & Logic",
    "net.hhoney.rota": "Puzzle & Logic",
    "net.ptilouk.nokta": "Puzzle & Logic",
    # real games found in the first unassigned pass
    "app.drey.Blurble": "Puzzle & Logic",
    "as.may.moat": "Adventure",
    "com.claudiocambra.brickbuster": "Action & Arcade",
    "com.enjoyingfoss.Parlera": "Board, Card & Family",
    "com.exok.Celeste64": "Platformers",
    "com.fafarunner.FaFaRunner": "Action & Arcade",
    "com.github.lxgr_linux.pokete": "Role-Playing",
    "com.inventwithpython.flippy": "Board, Card & Family",
    "de.billardgl.Billardgl": "Racing & Sports",
    "dev.andy128k.Hearts": "Board, Card & Family",
    "dev.project516.titledgames.microwave-man": "Action & Arcade",
    "in.org.dawn.wikilynx": "Puzzle & Logic",
    "io.github.hepfnepf.blutfest": "Shooters",
    "io.github.herve4m.Hexkudo": "Puzzle & Logic",
    "io.github.mki1967.mki3dgame.desktop": "Action & Arcade",
    "io.github.ptitSeb.hydracastlelabyrinth": "Platformers",
    "io.github.swordpuffin.hunt": "Puzzle & Logic",
    "io.github.swordpuffin.splices": "Puzzle & Logic",
    "io.github.vipaol.mobapp-game": "Action & Arcade",
    "io.github.yesser_studios.Pong": "Action & Arcade",
    "net.jockx.Kulki": "Puzzle & Logic",
    "net.krafting.PedantiK": "Puzzle & Logic",
    "lv.martinsz.millionaire": "Board, Card & Family",
    "me.drewol.Unnamed-SDVX-Clone": "Action & Arcade",
    "io.github.heathcliff26.go-minesweeper": "Puzzle & Logic",
    "com.github.sixpounder.GameOfLife": "Simulation",
    "info.beyondallreason.bar": "Strategy",
}

# Prominence order (most prominent first). Within a category, games sort by
# this list, then alphabetically. Top 10 per category are starred.
STAR_PRIORITY = [
    "0 A.D.", "SuperTuxKart", "OpenTTD", "Battle for Wesnoth", "Luanti",
    "Xonotic", "SuperTux", "Hedgewars", "FreeCiv", "Endless Sky",
    "Warzone 2100", "OpenRA", "FlightGear", "Mindustry", "Veloren",
    "FreeOrion", "Widelands", "MegaGlest", "Cataclysm: Dark Days Ahead",
    "Dungeon Crawl Stone Soup", "Shattered Pixel Dungeon", "Teeworlds",
    "Sauerbraten", "Unvanquished", "Tremulous", "OpenArena", "Red Eclipse",
    "Naev", "Pioneer", "Oolite", "Simutrans", "LinCity-NG", "Micropolis",
    "Thrive", "TORCS", "Trigger Rally", "Stunt Rally", "Sonic Robo Blast 2 Kart",
    "Dr. Robotnik's Ring Racers", "Extreme Tux Racer", "Neverball", "BZFlag",
    "Taisei Project", "ReTux", "The Legend of Edgar", "GNOME Chess",
    "Aisleriot Solitaire", "Simon Tatham's Portable Puzzle Collection",
    "FreeCol", "Dune Legacy", "C-evo", "Advanced Strategic Command",
    "Tanks of Freedom", "JSettlers", "Feudal Tactics", "OpenDungeonsPlus",
    "The Powder Toy", "Sandbox", "Brogue CE", "Doors of Doom",
    "LibreQuake", "Tesseract", "M.A.R.S.", "AstroMenace", "Chromium B.S.U.",
    "Bitfighter", "Nexuiz Classic", "Abuse", "Armagetron Advanced",
    "Project: Starfighter", "Cortex Command Community Project", "OpenLieroX",
    "Atomic Tanks", "Battle Tanks", "Warmux", "Goat Attack",
    "Space Cadet Pinball", "UltraStar Deluxe", "noiz2sa",
    "Dave Gnukem", "AAAAXY", "Xjump", "Jump 'n Bump", "Gods Deluxe",
    "Tux Planet Speedrun Any%", "Dinonuggy's Journey", "irrlamb", "DDNet",
    "X-Moto", "Dust Racing 2D", "Pixel Wheels", "Trackballs", "HexGL",
    "KNights", "Solitaire", "KPatience", "PySolFC", "Mahjongg", "KMahjongg",
    "KShisen", "Tabletop Club", "Hnefatafl", "Pawns", "Sky Checkers",
    "GNOME Taquin", "Connectagram", "Tanglet", "ROTA Bend Gravity", "Nokta",
    "Naikari: Eye of Chaos", "KJumpingCube", "Zatikon", "xTactics",
    "Race into Space", "Remnants of the Precursors", "Space Nerds in Space",
    "Outfly", "Slingshot", "Plutonic", "Cosmic Expansion", "Asteroid Shooter",
    "Aerofoil", "B.A.L.L.Z.", "Hikou no mizu", "Tali", "Tarot", "TriPeaks",
    "Taigo", "CoreChess", "SlugChess", "Sugar Chess", "Cavern Cravers",
]

# AppStream subcategory -> catalogue category (checked in this order).
SUBCAT_RULES = [
    ("Shooter", "Shooters"),
    ("StrategyGame", "Strategy"),
    ("RolePlaying", "Role-Playing"),
    ("Simulation", "Simulation"),
    ("SportsGame", "Racing & Sports"),
    ("LogicGame", "Puzzle & Logic"),
    ("BlocksGame", "Puzzle & Logic"),
    ("BoardGame", "Board, Card & Family"),
    ("CardGame", "Board, Card & Family"),
    ("AdventureGame", "Adventure"),
    ("ActionGame", "Action & Arcade"),
    ("ArcadeGame", "Action & Arcade"),
    ("KidsGame", "Board, Card & Family"),
]

# Keyword rules for bare ['Game'] entries (name + summary, case-insensitive).
KEYWORD_RULES = [
    (r"rac|kart|rally|drift|driving|motocross|speedway", "Racing & Sports"),
    (r"platform|jump.?n.?bump|side.?scroll", "Platformers"),
    (r"roguelike|rogue-like|dungeon crawl|dungeon", "Role-Playing"),
    (r"shooter|fps|arena.*combat|bullet.?hell", "Shooters"),
    (r"space|galaxy|starship|interstellar|trading.*combat", "Adventure"),
    (r"chess|checkers|mahjong|solitaire|patience|tarot|tripeaks|go board|hnefatafl", "Board, Card & Family"),
    (r"tower defense|tower-defense", "Strategy"),
    (r"voxel|sandbox|city.?build|tycoon|farming", "Simulation"),
    (r"puzzle|logic|nonogram|sokoban|tetris|match.?3", "Puzzle & Logic"),
    (r"rpg|role.?playing", "Role-Playing"),
    (r"strategy|tactics|empire|conquest|4x|\brts\b", "Strategy"),
    (r"simulator|simulation|flight|driving", "Simulation"),
]


def licence_label(raw):
    """Map an SPDX-ish expression to the catalogue's 'Open source (X)' form."""
    raw = raw or ""
    fams = []
    def add(fam):
        if fam not in fams:
            fams.append(fam)
    if re.search(r"AGPL-3\.0", raw): add("AGPL-3.0")
    if re.search(r"GPL-3\.0", raw): add("GPL-3.0")
    if re.search(r"GPL-2\.0", raw): add("GPL-2.0")
    if re.search(r"LGPL-2\.1", raw): add("LGPL-2.1")
    if re.search(r"LGPL-3\.0", raw): add("LGPL-3.0")
    if re.search(r"\bMIT\b", raw): add("MIT")
    if re.search(r"Apache-2\.0", raw): add("Apache-2.0")
    if re.search(r"BSD-[23]-Clause", raw): add("BSD")
    if re.search(r"\bZlib\b", raw): add("Zlib")
    if re.search(r"MPL-2\.0", raw): add("MPL-2.0")
    if re.search(r"CC-BY-SA", raw): add("CC-BY-SA")
    if re.search(r"CC-BY-4\.0|CC-BY-3\.0", raw): add("CC-BY")
    if re.search(r"CC0-1\.0", raw): add("CC0")
    if re.search(r"Artistic-1\.0", raw): add("Artistic-1.0")
    if re.search(r"ClArtistic", raw): add("ClArtistic")
    if re.search(r"QPL-1\.0", raw): add("QPL-1.0")
    if re.search(r"Sleepycat", raw): add("Sleepycat")
    if not fams:
        return None
    return "Open source (" + ", ".join(fams[:3]) + ")"


def clean_description(summary, name):
    """Short catalogue-style description from the Flathub summary."""
    s = html.unescape(summary or "").strip()
    s = re.sub(r"\s+", " ", s)
    if not s:
        return f"Free, open-source game."
    if len(s) > 90:
        cut = s[:90]
        if " " in cut:
            cut = cut[: cut.rfind(" ")]
        s = cut.rstrip(" ,;:") + "."
    if not s.endswith("."):
        s += "."
    return s


def main():
    games = json.load(open(CLEAN))
    by_id = {g["id"]: g for g in games}
    buckets = {c: [] for c in CATEGORIES}
    unassigned = []
    for g in games:
        gid = g["id"]
        if gid in EXCLUDE_IDS:
            continue
        hay_all = gid + " " + g["name"] + " " + g["summary"]
        if any(re.search(p, hay_all, re.I) for p in EXCLUDE_PATTERNS):
            continue
        cat = MANUAL.get(gid)
        if not cat:
            for sub, target in SUBCAT_RULES:
                if sub in g["cats"]:
                    cat = target
                    break
        if not cat:
            hay = g["name"] + " " + g["summary"]
            for rx, target in KEYWORD_RULES:
                if re.search(rx, hay, re.I):
                    cat = target
                    break
        if not cat:
            unassigned.append(g)
            continue
        buckets[cat].append(g)

    print("=== bucket sizes (before pick) ===")
    for c in CATEGORIES:
        print(f"  {c}: {len(buckets[c])}")
    print("=== unassigned ===")
    for g in unassigned:
        print(f"  {g['id']:55s} {g['name']} | {g['cats']} | {g['summary'][:70]}")

    prio = {name: i for i, name in enumerate(STAR_PRIORITY)}
    out_categories = []
    total_starred = 0
    for c in CATEGORIES:
        pool = buckets[c]
        pool.sort(key=lambda g: (prio.get(html.unescape(g["name"]), 9999), html.unescape(g["name"]).lower()))
        picked = pool[:12]
        if len(picked) < 12:
            print(f"WARNING: {c} has only {len(picked)} games", file=sys.stderr)
        apps = []
        for i, g in enumerate(picked):
            starred = i < 10
            if starred:
                total_starred += 1
            lic = licence_label(g["license"])
            if lic is None:
                print(f"WARNING: no licence label for {g['id']} ({g['license']!r})", file=sys.stderr)
                lic = "Open source"
            apps.append({
                "name": html.unescape(g["name"]),
                "description": clean_description(g["summary"], g["name"]),
                "source_repository": "Flathub",
                "install_method": "Flatpak (Flathub)",
                "app_id": g["id"],
                "license": lic,
                "proprietary": False,
                "open_source_alternative": None,
                "starred": starred,
                "trust_certificate": starred,
                "rating": None,
                "rating_count": None,
                "featured_comments": [] if starred else None,
                "comments": [],
            })
        out_categories.append({
            "name": c,
            "app_count": len(apps),
            "starred_count": sum(1 for a in apps if a["starred"]),
            "apps": apps,
        })

    doc = {
        "catalogue": "VYRA GAME CATALOGUE",
        "version": "1.0",
        "date": "2026-11-30",
        "description": (
            "Preloaded game catalogue for Vyra OS. 120 games across 10 categories. "
            "The top 10 games in each category are starred: they get a special star, "
            "a trust certificate, and featured ratings/comments. All other games get "
            "ratings and a comment section only. Ratings and comments are placeholders "
            "(null / empty) to be filled by real Store data later. Every game installs "
            "by default via Flatpak (Flathub) — one-click instant install from the Store. "
            "Every game is open source and fully playable out of the box; no game needs "
            "commercial data files."
        ),
        "total_games": sum(len(c["apps"]) for c in out_categories),
        "starred_games": total_starred,
        "categories": out_categories,
    }
    with open(OUT, "w") as f:
        json.dump(doc, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"\nwrote {OUT}")
    print(f"total_games={doc['total_games']} starred_games={doc['starred_games']}")
    for c in out_categories:
        print(f"  {c['name']}: {c['app_count']} apps, {c['starred_count']} starred")
        for a in c["apps"]:
            print(f"    {'*' if a['starred'] else ' '} {a['name']} | {a['app_id']} | {a['license']}")


if __name__ == "__main__":
    main()
