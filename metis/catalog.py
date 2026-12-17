"""Editable assumptions for a coaching exercise, not learned player proficiencies."""

ROLES = ("Top", "Jungle", "Mid", "Bot", "Support")

# One or more plausible jobs in the sandbox. The match archive has no lane labels.
_GROUPS = {
    "Top": "Cho'Gath|Darius|Fiora|Illaoi|Kayle|Riven|Sett|Singed|Teemo|Tryndamere|Urgot|Aatrox|Ambessa|Camille|Dr. Mundo|Gangplank|Garen|Gnar|Gragas|Gwen|Irelia|Jax|Jayce|K'Sante|Kennen|Kled|Malphite|Mordekaiser|Nasus|Olaf|Ornn|Quinn|Rek'Sai|Renekton|Rumble|Shen|Sion|Vayne|Volibear|Yorick|Zaahen",
    "Jungle": "Amumu|Bel'Veth|Briar|Ekko|Evelynn|Fiddlesticks|Graves|Hecarim|Karthus|Kayn|Kindred|Lillia|Master Yi|Nunu & Willump|Rammus|Rengar|Shaco|Udyr|Viego|Warwick|Diana|Elise|Ivern|Jarvan IV|Kha'Zix|Lee Sin|Naafiri|Nidalee|Nocturne|Pantheon|Qiyana|Sejuani|Shyvana|Skarner|Trundle|Vi|Wukong|Xin Zhao|Zac",
    "Mid": "Akshan|Aurelion Sol|Fizz|Heimerdinger|Kassadin|Katarina|Malzahar|Talon|Vel'Koz|Vladimir|Zed|Zoe|Ahri|Akali|Anivia|Annie|Aurora|Azir|Cassiopeia|Galio|Hwei|LeBlanc|Lissandra|Locke|Mel|Orianna|Ryze|Swain|Sylas|Syndra|Taliyah|Twisted Fate|Veigar|Vex|Viktor|Xerath|Yasuo|Yone",
    "Bot": "Draven|Nilah|Samira|Twitch|Aphelios|Ashe|Caitlyn|Corki|Ezreal|Jhin|Jinx|Kai'Sa|Kalista|Kog'Maw|Lucian|Miss Fortune|Sivir|Smolder|Tristana|Varus|Xayah|Yunara|Zeri|Ziggs",
    "Support": "Brand|Janna|Soraka|Taric|Yuumi|Zilean|Zyra|Alistar|Bard|Blitzcrank|Braum|Karma|Leona|Lulu|Lux|Maokai|Milio|Morgana|Nami|Nautilus|Neeko|Poppy|Pyke|Rakan|Rell|Renata Glasc|Senna|Seraphine|Sona|Tahm Kench|Thresh",
}
_FLEX = {
    "Top": "Akali|Aurora|Poppy|Yone|Pantheon|Ryze|Sylas|Trundle",
    "Jungle": "Maokai|Poppy|Shen|Volibear|Gragas|Rumble|Rek'Sai",
    "Mid": "Jayce|Karma|Neeko|Tristana|Corki|Ziggs|Lucian|Irelia|Rumble",
    "Bot": "Senna|Seraphine|Swain|Mel",
    "Support": "Ashe|Shen|Pantheon|Galio",
}
CHAMPIONS = sorted({name for group in _GROUPS.values() for name in group.split("|")})
LANES = {c: tuple(r for r in ROLES if c in (_GROUPS[r] + "|" + _FLEX[r]).split("|"))
         for c in CHAMPIONS}

# Non-exclusive binary scouting tags. A missing tag means no credit, not impossibility.
JOBS = {
    "start": "Alistar|Annie|Ashe|Bard|Blitzcrank|Diana|Galio|Gnar|Gragas|Jarvan IV|Kennen|Kled|Leona|Lissandra|Malphite|Maokai|Nautilus|Neeko|Nocturne|Ornn|Rakan|Rell|Sejuani|Seraphine|Sion|Skarner|Varus|Vi|Wukong|Yone|Zac",
    "zone": "Anivia|Annie|Aurora|Azir|Cassiopeia|Diana|Gangplank|Gnar|Hwei|Jarvan IV|Kennen|Lissandra|Miss Fortune|Neeko|Orianna|Renata Glasc|Rumble|Seraphine|Swain|Syndra|Taliyah|Veigar|Viktor|Wukong|Yone|Ziggs",
    "anchor": "Alistar|Braum|Dr. Mundo|Galio|Gnar|Gragas|Jarvan IV|K'Sante|Leona|Malphite|Maokai|Nautilus|Ornn|Poppy|Rek'Sai|Rell|Renekton|Sejuani|Shen|Sion|Skarner|Tahm Kench|Trundle|Volibear|Zac",
    "side": "Aatrox|Akali|Ambessa|Camille|Dr. Mundo|Fiora|Gwen|Irelia|Jax|K'Sante|Kled|LeBlanc|Mordekaiser|Nasus|Olaf|Quinn|Renekton|Shen|Sylas|Trundle|Tryndamere|Vayne|Volibear|Yasuo|Yone|Yorick|Zaahen",
    "move": "Bard|Galio|Kled|Nocturne|Pantheon|Quinn|Ryze|Shen|Sion|Taliyah|Twisted Fate",
    "clear": "Anivia|Aurora|Azir|Caitlyn|Corki|Gangplank|Hwei|Jayce|Jhin|Jinx|Karma|Lux|Mel|Orianna|Rumble|Ryze|Seraphine|Sivir|Smolder|Syndra|Taliyah|Tristana|Varus|Viktor|Xayah|Xerath|Ziggs",
    "reset": "Alistar|Anivia|Azir|Bard|Braum|Gragas|Janna|K'Sante|Lee Sin|Lulu|Maokai|Milio|Nami|Poppy|Renata Glasc|Tahm Kench|Taliyah|Thresh|Tristana|Veigar|Xin Zhao",
    "reach": "Ahri|Akali|Ambessa|Camille|Diana|Galio|Irelia|Jarvan IV|Kennen|Kled|LeBlanc|Malphite|Nocturne|Pantheon|Rakan|Sylas|Vi|Wukong|Yone|Zac",
}
TAGS = {c: [job for job, names in JOBS.items() if c in names.split("|")] for c in CHAMPIONS}
