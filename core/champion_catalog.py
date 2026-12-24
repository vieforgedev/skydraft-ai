"""Complete League of Legends champion catalog for Fearless Draft analysis (173 champs)."""

from __future__ import annotations

from core.models import ChampionSpec, Role

CHAMPION_CATALOG: tuple[ChampionSpec, ...] = (
    ChampionSpec("K'Sante", ("TOP",), "ENGAGE", "TANK", 6, 8),
    ChampionSpec("Rumble", ("TOP", "JUNGLE", "MID"), "POKE", "AP", 9, 7),
    ChampionSpec("Renekton", ("TOP", "MID"), "ENGAGE", "AD", 9, 5),
    ChampionSpec("Aatrox", ("TOP",), "ENGAGE", "AD", 7, 7),
    ChampionSpec("Gnar", ("TOP",), "SPLIT", "AD", 7, 8),
    ChampionSpec("Jax", ("TOP", "JUNGLE"), "SPLIT", "HYBRID", 6, 9),
    ChampionSpec("Gragas", ("TOP", "JUNGLE", "MID", "SUPPORT"), "ENGAGE", "AP", 7, 7),
    ChampionSpec("Jayce", ("TOP", "MID"), "POKE", "AD", 9, 6),
    ChampionSpec("Ornn", ("TOP",), "SCALING", "TANK", 5, 9),
    ChampionSpec("Ambessa", ("TOP", "JUNGLE"), "ENGAGE", "AD", 7, 8),
    ChampionSpec("Camille", ("TOP", "SUPPORT"), "PICK", "AD", 7, 9),
    ChampionSpec("Sion", ("TOP",), "ENGAGE", "TANK", 5, 8),
    ChampionSpec("Kennen", ("TOP", "MID"), "ENGAGE", "AP", 8, 7),
    ChampionSpec("Mordekaiser", ("TOP",), "SPLIT", "AP", 6, 7),
    ChampionSpec("Skarner", ("JUNGLE", "TOP"), "ENGAGE", "TANK", 8, 8),
    ChampionSpec("Sejuani", ("JUNGLE", "TOP"), "ENGAGE", "TANK", 7, 7),
    ChampionSpec("Vi", ("JUNGLE",), "PICK", "AD", 8, 6),
    ChampionSpec("Maokai", ("JUNGLE", "SUPPORT", "TOP"), "ENGAGE", "AP", 7, 8),
    ChampionSpec("Viego", ("JUNGLE",), "PICK", "AD", 7, 8),
    ChampionSpec("Xin Zhao", ("JUNGLE",), "ENGAGE", "AD", 9, 5),
    ChampionSpec("Lee Sin", ("JUNGLE",), "PICK", "AD", 9, 5),
    ChampionSpec("Poppy", ("JUNGLE", "SUPPORT", "TOP"), "PROTECT", "TANK", 8, 7),
    ChampionSpec("Zyra", ("JUNGLE", "SUPPORT"), "POKE", "AP", 9, 6),
    ChampionSpec("Ivern", ("JUNGLE",), "PROTECT", "AP", 7, 8),
    ChampionSpec("Nocturne", ("JUNGLE",), "PICK", "AD", 7, 6),
    ChampionSpec("Wukong", ("JUNGLE", "TOP"), "ENGAGE", "AD", 7, 7),
    ChampionSpec("Jarvan IV", ("JUNGLE",), "ENGAGE", "AD", 8, 6),
    ChampionSpec("Nidalee", ("JUNGLE",), "POKE", "AP", 10, 4),
    ChampionSpec("Lillia", ("JUNGLE",), "SCALING", "AP", 6, 9),
    ChampionSpec("Azir", ("MID",), "SCALING", "AP", 6, 10),
    ChampionSpec("Orianna", ("MID",), "SCALING", "AP", 7, 9),
    ChampionSpec("Ahri", ("MID",), "PICK", "AP", 8, 7),
    ChampionSpec("Corki", ("MID", "BOT"), "POKE", "HYBRID", 8, 8),
    ChampionSpec("Sylas", ("MID", "TOP"), "ENGAGE", "AP", 7, 8),
    ChampionSpec("Taliyah", ("MID", "JUNGLE"), "PICK", "AP", 8, 8),
    ChampionSpec("Tristana", ("MID", "BOT"), "SPLIT", "AD", 8, 8),
    ChampionSpec("Aurora", ("MID", "TOP"), "PICK", "AP", 8, 8),
    ChampionSpec("Yone", ("MID", "TOP"), "SPLIT", "HYBRID", 6, 9),
    ChampionSpec("Hwei", ("MID", "BOT"), "POKE", "AP", 7, 8),
    ChampionSpec("Syndra", ("MID",), "PICK", "AP", 8, 8),
    ChampionSpec("Galio", ("MID", "SUPPORT"), "PROTECT", "AP", 7, 7),
    ChampionSpec("LeBlanc", ("MID",), "PICK", "AP", 9, 6),
    ChampionSpec("Viktor", ("MID",), "SCALING", "AP", 6, 9),
    ChampionSpec("Akali", ("MID", "TOP"), "PICK", "AP", 7, 8),
    ChampionSpec("Varus", ("BOT", "TOP"), "POKE", "HYBRID", 9, 6),
    ChampionSpec("Ashe", ("BOT", "SUPPORT"), "PICK", "AD", 9, 6),
    ChampionSpec("Kalista", ("BOT",), "ENGAGE", "AD", 10, 4),
    ChampionSpec("Kai'Sa", ("BOT",), "SCALING", "HYBRID", 6, 9),
    ChampionSpec("Ezreal", ("BOT",), "POKE", "AD", 8, 7),
    ChampionSpec("Jhin", ("BOT",), "PICK", "AD", 8, 6),
    ChampionSpec("Xayah", ("BOT",), "PROTECT", "AD", 7, 8),
    ChampionSpec("Zeri", ("BOT",), "SCALING", "AD", 5, 10),
    ChampionSpec("Smolder", ("BOT", "MID"), "SCALING", "HYBRID", 4, 10),
    ChampionSpec("Lucian", ("BOT", "MID"), "PICK", "AD", 9, 6),
    ChampionSpec("Caitlyn", ("BOT",), "POKE", "AD", 10, 7),
    ChampionSpec("Jinx", ("BOT",), "SCALING", "AD", 5, 10),
    ChampionSpec("Aphelios", ("BOT",), "SCALING", "AD", 5, 10),
    ChampionSpec("Rell", ("SUPPORT", "JUNGLE"), "ENGAGE", "TANK", 8, 7),
    ChampionSpec("Nautilus", ("SUPPORT",), "ENGAGE", "TANK", 8, 6),
    ChampionSpec("Leona", ("SUPPORT",), "ENGAGE", "TANK", 8, 6),
    ChampionSpec("Rakan", ("SUPPORT",), "ENGAGE", "TANK", 7, 8),
    ChampionSpec("Alistar", ("SUPPORT",), "ENGAGE", "TANK", 7, 7),
    ChampionSpec("Braum", ("SUPPORT",), "PROTECT", "TANK", 6, 8),
    ChampionSpec("Renata Glasc", ("SUPPORT",), "PROTECT", "AP", 7, 8),
    ChampionSpec("Neeko", ("SUPPORT", "MID"), "ENGAGE", "AP", 9, 6),
    ChampionSpec("Karma", ("SUPPORT", "MID", "TOP"), "POKE", "AP", 9, 5),
    ChampionSpec("Nami", ("SUPPORT",), "PROTECT", "AP", 8, 6),
    ChampionSpec("Thresh", ("SUPPORT",), "PICK", "TANK", 7, 7),
    ChampionSpec("Lulu", ("SUPPORT",), "PROTECT", "AP", 7, 8),
    ChampionSpec("Tahm Kench", ("SUPPORT", "TOP"), "PROTECT", "TANK", 6, 8),
    ChampionSpec("Milio", ("SUPPORT",), "PROTECT", "AP", 6, 9),
    ChampionSpec("Ryze", ("MID", "TOP"), "SCALING", "AP", 7, 9),
    ChampionSpec("Pantheon", ("SUPPORT", "JUNGLE", "TOP", "MID"), "PICK", "AD", 9, 5),
    ChampionSpec("Gwen", ("TOP", "JUNGLE"), "SPLIT", "AP", 5, 10),
    ChampionSpec("Bard", ("SUPPORT",), "PICK", "AP", 8, 7),
    ChampionSpec("Miss Fortune", ("BOT",), "ENGAGE", "AD", 8, 7),
    ChampionSpec("Yunara", ("BOT",), "SCALING", "AD", 6, 9),
    ChampionSpec("Annie", ("MID", "SUPPORT"), "ENGAGE", "AP", 8, 7),
    ChampionSpec("Sivir", ("BOT",), "SCALING", "AD", 6, 9),
    ChampionSpec("Trundle", ("JUNGLE", "TOP"), "SPLIT", "AD", 8, 6),
    ChampionSpec("Naafiri", ("JUNGLE", "MID"), "PICK", "AD", 8, 7),
    ChampionSpec("Yorick", ("TOP",), "SPLIT", "AD", 6, 8),
    ChampionSpec("Seraphine", ("SUPPORT", "BOT", "MID"), "PROTECT", "AP", 7, 8),
    ChampionSpec("Senna", ("SUPPORT", "BOT"), "SCALING", "AD", 7, 9),
    ChampionSpec("Ziggs", ("BOT", "MID"), "POKE", "AP", 9, 7),
    ChampionSpec("Cassiopeia", ("MID", "TOP"), "SCALING", "AP", 6, 9),
    ChampionSpec("Anivia", ("MID",), "SCALING", "AP", 6, 9),
    ChampionSpec("Elise", ("JUNGLE", "SUPPORT"), "PICK", "AP", 10, 4),
    ChampionSpec("Dr. Mundo", ("TOP", "JUNGLE"), "SCALING", "TANK", 4, 9),
    ChampionSpec("Shen", ("TOP", "SUPPORT"), "PROTECT", "TANK", 7, 7),
    ChampionSpec("Twisted Fate", ("MID", "TOP", "BOT"), "PICK", "HYBRID", 8, 6),
    ChampionSpec("Cho'Gath", ("TOP", "MID"), "ENGAGE", "TANK", 5, 9),
    ChampionSpec("Zaahen", ("TOP", "JUNGLE"), "ENGAGE", "AD", 7, 8),
    ChampionSpec("Blitzcrank", ("SUPPORT",), "PICK", "TANK", 8, 6),
    ChampionSpec("Olaf", ("TOP", "JUNGLE"), "ENGAGE", "AD", 9, 6),
    ChampionSpec("Mel", ("MID", "SUPPORT", "BOT"), "POKE", "AP", 7, 8),
    ChampionSpec("Rek'Sai", ("JUNGLE", "TOP"), "PICK", "AD", 9, 5),
    ChampionSpec("Yasuo", ("MID", "TOP", "BOT"), "ENGAGE", "AD", 7, 8),
    ChampionSpec("Qiyana", ("MID", "JUNGLE"), "PICK", "AD", 8, 6),
    ChampionSpec("Pyke", ("SUPPORT",), "PICK", "AD", 9, 4),
    ChampionSpec("Volibear", ("JUNGLE", "TOP"), "ENGAGE", "HYBRID", 8, 6),
    ChampionSpec("Draven", ("BOT",), "PICK", "AD", 10, 6),
    ChampionSpec("Zed", ("MID", "JUNGLE"), "PICK", "AD", 8, 7),
    ChampionSpec("Vayne", ("BOT", "TOP"), "SPLIT", "AD", 5, 10),
    ChampionSpec("Malphite", ("TOP", "MID", "SUPPORT"), "ENGAGE", "TANK", 5, 8),
    ChampionSpec("Kled", ("TOP", "MID"), "ENGAGE", "AD", 9, 5),
    ChampionSpec("Zoe", ("MID",), "POKE", "AP", 8, 6),
    ChampionSpec("Aurelion Sol", ("MID",), "SCALING", "AP", 4, 10),
    ChampionSpec("Gangplank", ("TOP",), "SCALING", "AD", 6, 9),
    ChampionSpec("Swain", ("MID", "SUPPORT", "BOT"), "ENGAGE", "AP", 6, 8),
    ChampionSpec("Vladimir", ("MID", "TOP"), "SCALING", "AP", 4, 10),
    ChampionSpec("Irelia", ("TOP", "MID"), "SPLIT", "AD", 8, 6),
    ChampionSpec("Brand", ("SUPPORT", "JUNGLE", "MID"), "POKE", "AP", 7, 8),
    ChampionSpec("Shyvana", ("JUNGLE", "TOP"), "SCALING", "HYBRID", 5, 8),
    ChampionSpec("Sett", ("TOP", "SUPPORT"), "ENGAGE", "AD", 8, 6),
    ChampionSpec("Lissandra", ("MID",), "ENGAGE", "AP", 7, 7),
    ChampionSpec("Garen", ("TOP", "MID"), "SPLIT", "AD", 6, 7),
    ChampionSpec("Xerath", ("SUPPORT", "MID"), "POKE", "AP", 7, 8),
    ChampionSpec("Urgot", ("TOP",), "SPLIT", "AD", 6, 8),
    ChampionSpec("Taric", ("SUPPORT",), "PROTECT", "TANK", 5, 9),
    ChampionSpec("Locke", ("MID", "JUNGLE"), "PICK", "AP", 7, 8),
    ChampionSpec("Kha'Zix", ("JUNGLE",), "PICK", "AD", 7, 8),
    ChampionSpec("Yuumi", ("SUPPORT",), "PROTECT", "AP", 4, 9),
    ChampionSpec("Morgana", ("SUPPORT", "JUNGLE"), "PROTECT", "AP", 7, 6),
    ChampionSpec("Kog'Maw", ("BOT",), "SCALING", "HYBRID", 4, 10),
    ChampionSpec("Kindred", ("JUNGLE",), "SCALING", "AD", 7, 9),
    ChampionSpec("Fiora", ("TOP",), "SPLIT", "AD", 7, 9),
    ChampionSpec("Diana", ("JUNGLE", "MID"), "ENGAGE", "AP", 7, 7),
    ChampionSpec("Vex", ("MID",), "PICK", "AP", 7, 7),
    ChampionSpec("Soraka", ("SUPPORT",), "PROTECT", "AP", 6, 8),
    ChampionSpec("Amumu", ("JUNGLE", "SUPPORT"), "ENGAGE", "TANK", 6, 7),
    ChampionSpec("Warwick", ("JUNGLE", "TOP"), "PICK", "HYBRID", 8, 5),
    ChampionSpec("Lux", ("SUPPORT", "MID"), "POKE", "AP", 8, 6),
    ChampionSpec("Janna", ("SUPPORT",), "PROTECT", "AP", 7, 8),
    ChampionSpec("Fiddlesticks", ("JUNGLE", "SUPPORT"), "ENGAGE", "AP", 6, 8),
    ChampionSpec("Zilean", ("SUPPORT", "MID"), "PROTECT", "AP", 5, 9),
    ChampionSpec("Zac", ("JUNGLE", "TOP", "SUPPORT"), "ENGAGE", "TANK", 6, 8),
    ChampionSpec("Veigar", ("MID", "BOT"), "SCALING", "AP", 4, 10),
    ChampionSpec("Udyr", ("JUNGLE", "TOP"), "ENGAGE", "TANK", 7, 7),
    ChampionSpec("Tryndamere", ("TOP",), "SPLIT", "AD", 7, 8),
    ChampionSpec("Riven", ("TOP",), "SPLIT", "AD", 7, 7),
    ChampionSpec("Nasus", ("TOP",), "SPLIT", "TANK", 3, 9),
    ChampionSpec("Twitch", ("BOT", "SUPPORT"), "SCALING", "AD", 6, 9),
    ChampionSpec("Sona", ("SUPPORT",), "PROTECT", "AP", 4, 9),
    ChampionSpec("Quinn", ("TOP",), "SPLIT", "AD", 8, 6),
    ChampionSpec("Nilah", ("BOT",), "ENGAGE", "AD", 5, 9),
    ChampionSpec("Malzahar", ("MID",), "PICK", "AP", 6, 8),
    ChampionSpec("Kassadin", ("MID",), "SCALING", "AP", 3, 10),
    ChampionSpec("Karthus", ("JUNGLE", "BOT"), "SCALING", "AP", 5, 9),
    ChampionSpec("Ekko", ("JUNGLE", "MID"), "PICK", "AP", 6, 8),
    ChampionSpec("Talon", ("JUNGLE", "MID"), "PICK", "AD", 8, 6),
    ChampionSpec("Singed", ("TOP",), "SPLIT", "TANK", 5, 8),
    ChampionSpec("Rammus", ("JUNGLE",), "ENGAGE", "TANK", 6, 7),
    ChampionSpec("Hecarim", ("JUNGLE",), "ENGAGE", "AD", 7, 7),
    ChampionSpec("Darius", ("TOP",), "SPLIT", "AD", 8, 6),
    ChampionSpec("Akshan", ("MID", "TOP"), "PICK", "AD", 9, 6),
    ChampionSpec("Bel'Veth", ("JUNGLE",), "SPLIT", "AD", 7, 9),
    ChampionSpec("Briar", ("JUNGLE",), "PICK", "AD", 7, 7),
    ChampionSpec("Evelynn", ("JUNGLE",), "PICK", "AP", 4, 8),
    ChampionSpec("Fizz", ("MID",), "PICK", "AP", 6, 7),
    ChampionSpec("Graves", ("JUNGLE",), "SPLIT", "AD", 7, 8),
    ChampionSpec("Heimerdinger", ("SUPPORT", "TOP", "MID"), "POKE", "AP", 9, 6),
    ChampionSpec("Illaoi", ("TOP",), "SPLIT", "AD", 6, 7),
    ChampionSpec("Katarina", ("MID",), "PICK", "HYBRID", 5, 8),
    ChampionSpec("Kayle", ("TOP", "MID"), "SCALING", "HYBRID", 3, 10),
    ChampionSpec("Kayn", ("JUNGLE",), "SPLIT", "AD", 5, 8),
    ChampionSpec("Master Yi", ("JUNGLE",), "SCALING", "AD", 4, 9),
    ChampionSpec("Nunu & Willump", ("JUNGLE",), "ENGAGE", "TANK", 8, 6),
    ChampionSpec("Rengar", ("JUNGLE", "TOP"), "PICK", "AD", 8, 7),
    ChampionSpec("Samira", ("BOT",), "ENGAGE", "AD", 7, 8),
    ChampionSpec("Shaco", ("JUNGLE", "SUPPORT"), "PICK", "HYBRID", 8, 5),
    ChampionSpec("Teemo", ("TOP",), "POKE", "AP", 7, 6),
    ChampionSpec("Vel'Koz", ("SUPPORT", "MID"), "POKE", "AP", 7, 8),
)

CHAMPIONS_BY_LOWER: dict[str, ChampionSpec] = {
    spec.name.lower(): spec for spec in CHAMPION_CATALOG
}


def resolve_champion(name: str) -> ChampionSpec | None:
    """Resolve champion name case-insensitively with trimmed whitespace."""
    cleaned = name.strip().lower()
    return CHAMPIONS_BY_LOWER.get(cleaned)


def canonical_champion_name(name: str) -> str:
    """Return canonical champion name if known, otherwise stripped input."""
    spec = resolve_champion(name)
    return spec.name if spec is not None else name.strip()


def champions_for_role(role: Role) -> tuple[ChampionSpec, ...]:
    """Return all catalog champions playable in the specified role."""
    return tuple(spec for spec in CHAMPION_CATALOG if role in spec.roles)


DDRAGON_VERSION = "16.24.1"

_DDRAGON_KEY_OVERRIDES: dict[str, str] = {
    "Bel'Veth": "Belveth",
    "Cho'Gath": "Chogath",
    "Kai'Sa": "Kaisa",
    "Kha'Zix": "Khazix",
    "LeBlanc": "Leblanc",
    "Nunu & Willump": "Nunu",
    "Renata Glasc": "Renata",
    "Vel'Koz": "Velkoz",
    "Wukong": "MonkeyKing",
}


def ddragon_champion_key(name: str) -> str:
    """Return official Riot Data Dragon champion image key for runtime CDN portrait loading."""
    canonical = canonical_champion_name(name)
    if canonical in _DDRAGON_KEY_OVERRIDES:
        return _DDRAGON_KEY_OVERRIDES[canonical]
    return "".join(ch for ch in canonical if ch.isalnum())


def is_flex_champion(name: str) -> bool:
    """Return True if the champion is viable across 2 or more pro roles."""
    spec = resolve_champion(name)
    return bool(spec and len(spec.roles) >= 2)
