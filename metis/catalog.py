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
    "Top": "Varus|Akali|Aurora|Poppy|Yone|Pantheon|Ryze|Sylas|Trundle",
    "Jungle": "Ambessa|Maokai|Poppy|Shen|Volibear|Gragas|Rumble|Rek'Sai",
    "Mid": "Jayce|Karma|Neeko|Tristana|Corki|Ziggs|Lucian|Irelia|Rumble",
    "Bot": "Senna|Seraphine|Swain|Mel",
    "Support": "Ashe|Shen|Pantheon|Galio",
}
CHAMPIONS = sorted({name for group in _GROUPS.values() for name in group.split("|")})
LANES = {c: tuple(r for r in ROLES if c in (_GROUPS[r] + "|" + _FLEX[r]).split("|"))
         for c in CHAMPIONS}

# Non-exclusive binary scouting tags. A missing tag means no credit, not impossibility.
JOBS = {
    "start": "Alistar|Amumu|Annie|Ashe|Bard|Blitzcrank|Briar|Diana|Fiddlesticks|Galio|Gnar|Gragas|Hecarim|Jarvan IV|Kennen|Kled|Leona|Lillia|Lissandra|Malphite|Maokai|Naafiri|Nautilus|Neeko|Nocturne|Nunu & Willump|Ornn|Qiyana|Rakan|Rammus|Rell|Sejuani|Seraphine|Sett|Sion|Skarner|Sona|Varus|Vex|Vi|Warwick|Wukong|Yone|Zac|Zyra",
    "zone": "Amumu|Anivia|Annie|Aphelios|Aurelion Sol|Aurora|Azir|Brand|Cassiopeia|Cho'Gath|Diana|Fiddlesticks|Gangplank|Gnar|Heimerdinger|Hwei|Jarvan IV|Karthus|Kennen|Kindred|Lissandra|Malzahar|Miss Fortune|Morgana|Neeko|Nunu & Willump|Orianna|Qiyana|Renata Glasc|Rumble|Samira|Seraphine|Shyvana|Swain|Syndra|Taliyah|Teemo|Veigar|Vel'Koz|Viktor|Vladimir|Wukong|Yone|Ziggs|Zyra",
    "anchor": "Alistar|Amumu|Braum|Cho'Gath|Darius|Dr. Mundo|Galio|Garen|Gnar|Gragas|Hecarim|Illaoi|Jarvan IV|K'Sante|Leona|Malphite|Maokai|Nautilus|Nunu & Willump|Ornn|Poppy|Rammus|Rek'Sai|Rell|Renekton|Sejuani|Sett|Shen|Shyvana|Singed|Sion|Skarner|Tahm Kench|Taric|Trundle|Udyr|Urgot|Volibear|Warwick|Zac",
    "side": "Aatrox|Akali|Akshan|Ambessa|Bel'Veth|Camille|Darius|Dr. Mundo|Ekko|Fiora|Fizz|Garen|Gwen|Illaoi|Irelia|Jax|K'Sante|Kassadin|Kayle|Kled|LeBlanc|Master Yi|Mordekaiser|Nasus|Olaf|Quinn|Renekton|Riven|Sett|Shen|Sylas|Teemo|Trundle|Tryndamere|Udyr|Urgot|Vayne|Vladimir|Volibear|Warwick|Yasuo|Yone|Yorick|Zaahen|Zed",
    "move": "Bard|Briar|Galio|Kled|Nocturne|Pantheon|Quinn|Ryze|Shen|Sion|Taliyah|Talon|Twisted Fate",
    "clear": "Anivia|Aurelion Sol|Aurora|Azir|Brand|Caitlyn|Corki|Ekko|Gangplank|Graves|Heimerdinger|Hwei|Jayce|Jhin|Jinx|Karma|Karthus|Lux|Malzahar|Mel|Morgana|Neeko|Orianna|Rumble|Ryze|Seraphine|Sivir|Smolder|Syndra|Taliyah|Tristana|Twisted Fate|Varus|Veigar|Vel'Koz|Viktor|Xayah|Xerath|Zeri|Ziggs|Zilean|Zyra",
    "reset": "Alistar|Amumu|Anivia|Azir|Bard|Braum|Gragas|Heimerdinger|Ivern|Janna|K'Sante|Kindred|Lee Sin|Lulu|Maokai|Milio|Morgana|Nami|Poppy|Renata Glasc|Sett|Singed|Sona|Tahm Kench|Taliyah|Taric|Thresh|Tristana|Veigar|Xin Zhao|Zilean|Zyra",
    "reach": "Ahri|Akali|Akshan|Ambessa|Amumu|Briar|Camille|Diana|Ekko|Elise|Evelynn|Fiddlesticks|Fizz|Galio|Hecarim|Irelia|Jarvan IV|Kai'Sa|Kassadin|Katarina|Kayn|Kennen|Kha'Zix|Kled|LeBlanc|Malphite|Master Yi|Naafiri|Nilah|Nocturne|Pantheon|Pyke|Qiyana|Rakan|Rengar|Riven|Shaco|Sylas|Talon|Vex|Vi|Viego|Warwick|Wukong|Yone|Zac|Zed",
}
TAGS = {c: [job for job, names in JOBS.items() if c in names.split("|")] for c in CHAMPIONS}
