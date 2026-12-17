"""Verify and index unmodified Data Dragon static art used by the local UI.

Uses the public CDN only if --fetch is specified. No API key or player data.
Before distribution see Riot developer requirements and metis/open/NOTICE.md.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from metis.catalog import CHAMPIONS  # noqa: E402

MAP = "16.11.1"
ART = "16.24.1"
FILES = {
    "16.11.1.png": (
        f"{MAP}/img/map/map11.png",
        "d5cdcf93ee285cb6887648468063105002d669f5e005a6691b763ade61fb74ce",
    ),
    "champs.json": (
        f"{ART}/data/en_US/champion.json",
        "c47e02b044da40345fe32c66333c1784fc0c6a7ac95e114a70ef732f3ee9f540",
    ),
}
for i, digest in enumerate(
    (
        "a878620e5e95f10060d2aae2e28f2e70e109c1a77cbac3eb7af207ab23ed7e44",
        "2ebf8e73fb497a9f418e1e517112969967109d0463e82b35396f01c267f7af0c",
        "8cbfaefde2b6c1f4e54fcd54cd0174525e60e2f914b112a23a6f7e5a3cf3cc06",
        "d4b5a64205c541693dd8d14ef1cf12fa410ea4c71267f9eefd8ec797a62a6435",
        "1bff6d703f2de921fb554a04e6ae7dc67e262b1996013c2732d71b2cbf72f9ac",
        "8f8c5b90feaa583b3c75f338c12dd900790332607392e456bf92b4649c20ff20",
    )
):
    FILES[f"champion{i}.png"] = (f"{ART}/img/sprite/champion{i}.png", digest)


# Unmodified loading portraits for scouting and the tied-role studies.
STUDIES = {
    "Ahri": (
        "Ahri_0.jpg",
        "e5934d486f45e7a0cdefdd16aec31ff52ba6172996b3d316229986b0c7c4595a",
    ),
    "Aurora": (
        "Aurora_0.jpg",
        "a478223220be861aa1ea72824bb62740863c07ec751ddaeb6fdf401d62c69064",
    ),
    "Bard": (
        "Bard_0.jpg",
        "7d3250e1d5bf1408ad35a137dbff14baef0ea8ba446f6280828988f3145052f2",
    ),
    "Camille": (
        "Camille_0.jpg",
        "ec9f2926fa2c18edcfe303c7eac625f8467134d19ede7868c56adaa6808b0bce",
    ),
    "Cassiopeia": (
        "Cassiopeia_0.jpg",
        "8997329ada1303aa3e58c8bb07c6637371dedc1b878dbdb5f80f0d367d2d5078",
    ),
    "Jayce": (
        "Jayce_0.jpg",
        "0dd5e5fa272d76df9f21cc3a051c8a2f58c29744db651c13980d48df9c47adcc",
    ),
    "Jhin": (
        "Jhin_0.jpg",
        "e08617483fc8fa29412733fa3456280bd651a47682917e5e92b68702042f8612",
    ),
    "Kalista": (
        "Kalista_0.jpg",
        "a8e91691dd4ed5dadeb0e1760ef272a05baaa3d970c9268c2cf8172df9807001",
    ),
    "Lee Sin": (
        "LeeSin_0.jpg",
        "c16689dda60145af1849c8a4934d719de76cdede8d85afdf264e18255f113bf0",
    ),
    "Leona": (
        "Leona_0.jpg",
        "612ee39a584a862502a0c314578d71c51cd05b593a7f79c984f65b2c12c5ee60",
    ),
    "Locke": (
        "Locke_0.jpg",
        "371cf51366290ec9a1318de4095c3fd457158e5a0b24bdc3af4040fc9b2c9e57",
    ),
    "Milio": (
        "Milio_0.jpg",
        "734527827bb6011e05b8ffc1df651aee29a86e133d2dbfc448acbd9dc2600426",
    ),
    "Naafiri": (
        "Naafiri_0.jpg",
        "13efd338e6ef49ee85b6810d19abfac8a5f011887997bd29774d564ff770bbea",
    ),
    "Nocturne": (
        "Nocturne_0.jpg",
        "79d5a37b4957162329f71936d3d2ab211ec23c6529313f4a0febde0065cba233",
    ),
    "Olaf": (
        "Olaf_0.jpg",
        "e8a56828ecbdd08c26fe5a30a2caaabd47bcdab1d5d4a60fe22b3296836aacb6",
    ),
    "Ornn": (
        "Ornn_0.jpg",
        "99614ba0b62f61e10d0b1ad92fec36d995a2e3e0846283cf8d8f061c1afb0921",
    ),
    "Renata Glasc": (
        "Renata_0.jpg",
        "ed870d9a3e3f599cc4d1c6f5130b047b459742176036770ebef9961d011866d4",
    ),
    "Renekton": (
        "Renekton_0.jpg",
        "31fcd4865735bc1cba5cb840ff834a7893898198bc932767da88fa71216d7b0d",
    ),
    "Seraphine": (
        "Seraphine_0.jpg",
        "e8e70ab8305f8dda6de97df3e36b9dbfc6f8d40a38f4c2720a1c503b9344e3a5",
    ),
    "Skarner": (
        "Skarner_0.jpg",
        "204628b29773717a1f51e52a388618bf32dff2c1cfb0e47b2375431fd5c22d06",
    ),
    "Syndra": (
        "Syndra_0.jpg",
        "9b48c1135ac9bccb38bddd98566c3be67039b2de193339a5a820df3c204d06b2",
    ),
    "Yorick": (
        "Yorick_0.jpg",
        "c7ea9b808e75e51676f5dea5abcc9674b7ec49d1e4143d49afff5813b14ec506",
    ),
    "Ziggs": (
        "Ziggs_0.jpg",
        "41b46d4a4a1b5f5ddaa04f49ffb18764ecd9156c7e31091a2593f77a7bfe7956",
    ),
}

GALLERY = {
    "Aatrox": (
        "splash-Aatrox_0.jpg",
        "069063d4b8c378dd7fdb44a1a83e21a6c5c84e4ad45e47ee08e8cfd438a1c3c5",
    ),
    "Akali": (
        "splash-Akali_0.jpg",
        "b527633cee673efb2c873511f3621f4e6049668556bcc8430585827c3feb775e",
    ),
    "Alistar": (
        "splash-Alistar_0.jpg",
        "e745a226b2cb0dd71355ff11b1b131261a5e0d55d6ea5728f9259891f5551dad",
    ),
    "Ambessa": (
        "splash-Ambessa_0.jpg",
        "f02479cd7fbb8849164437098dfd1db3a6f26d070b6f3e1f943b2580cf6bbccf",
    ),
    "Annie": (
        "splash-Annie_0.jpg",
        "edad0269013114402d1d829b42ec052b9f9b8171dea19b1f1624c3ebab9a45f2",
    ),
    "Ashe": (
        "splash-Ashe_0.jpg",
        "2c8ca3fcf121d7c8fe88bfe88f07062ee3a7bbc44674e95e0105d9bacdc09035",
    ),
    "Aurora": (
        "splash-Aurora_0.jpg",
        "ad37e7844a2ac2870eab94007b9dfda4fffe8d9b48d2bfe529a836c779d11004",
    ),
    "Azir": (
        "splash-Azir_0.jpg",
        "a8ef52d149b22eeeb0286da547de643387b724c8d5564b9d7c816cda1dc8500a",
    ),
    "Bard": (
        "splash-Bard_0.jpg",
        "22fd6d421531c4180c2aab0461fea7d0857feadc211f87e06db1a952c27ebdcd",
    ),
    "Caitlyn": (
        "splash-Caitlyn_0.jpg",
        "3e164b540b074edd792f4444ab1efe6d887143260a24fd99681e95a982e659cc",
    ),
    "Camille": (
        "splash-Camille_0.jpg",
        "f6e1f6bb9698066bcafa532632f0a1a77cbf86ee6c1dc0bb9fa027514cda424c",
    ),
    "Cassiopeia": (
        "splash-Cassiopeia_0.jpg",
        "3ecd23a8db20e87bcdfe3faf4e9b6baedd1663073a1121bb34d2ca799060daef",
    ),
    "Dr. Mundo": (
        "splash-DrMundo_0.jpg",
        "2f3e387eb8c4594063289bfa15a603bdbcd53f54b16ede68f269d2e0a2b1040a",
    ),
    "Ezreal": (
        "splash-Ezreal_0.jpg",
        "447e6acac61e08312324c4c07c59cb9352bfe9637af60807697d62ee6fe9d33c",
    ),
    "Galio": (
        "splash-Galio_0.jpg",
        "3c1e6e34de3789c5757c2f2e4b9d7a4b6685cfbb5e9c85aebcf9f7d77bb8c940",
    ),
    "Gragas": (
        "splash-Gragas_0.jpg",
        "0c35caed01c2b995656c4db5bffa34aeca9b8f304b48819a6d4808967587e043",
    ),
    "Gwen": (
        "splash-Gwen_0.jpg",
        "7abdd112d3af8f760cf85a14fbbb9a8507a3094716f96726184b50351b687701",
    ),
    "Jarvan IV": (
        "splash-JarvanIV_0.jpg",
        "cf490471a52a53a78e8dc9ff438cdcd24ce418a7c30d58c785a908de8b49ce3e",
    ),
    "Jax": (
        "splash-Jax_0.jpg",
        "914a2f28d170d9c7329bffa466b548388871723386beb5e49bc366ad3742bb96",
    ),
    "Jayce": (
        "splash-Jayce_0.jpg",
        "8eba72eb9c471313d083c129fc23748e304227261f9671346aeb486f46c6b262",
    ),
    "Jhin": (
        "splash-Jhin_0.jpg",
        "42e6bf54555b2981c12142d1640cd33d7fb16ef90b7c3bebbb7a949c97b48188",
    ),
    "K'Sante": (
        "splash-KSante_0.jpg",
        "1c20b44cf1b352e38114ee507bcb072c0d478b58b4060f27730e550258fdccc8",
    ),
    "Kalista": (
        "splash-Kalista_0.jpg",
        "513aa68398ca94e8153ebb9b0c717666eb24973e0d1ba1ced3c8dd61674d396e",
    ),
    "Karma": (
        "splash-Karma_0.jpg",
        "2c4310880f404da8da7a9199759ea5dc0609ed44aed47153f7c2bfc2b9ce2f62",
    ),
    "Lee Sin": (
        "splash-LeeSin_0.jpg",
        "11b9ba21ed6863f2367f1adc85b8dee8c77c4cc781fc65d144fa7ccbbc72b353",
    ),
    "Lucian": (
        "splash-Lucian_0.jpg",
        "30da4f47729e3d2405d05e2527fe69d896092b664645614af653da462ff389f3",
    ),
    "Lulu": (
        "splash-Lulu_0.jpg",
        "0fa34d37da9d6a97a2f9c095716dfa1b4c8b98ecdb9369c3bebe1e1847000a1d",
    ),
    "Malphite": (
        "splash-Malphite_0.jpg",
        "5448c1abac884e1ebb19dc01495524ebd7fcaa14f6dfb09c81deea6c2f942c6c",
    ),
    "Maokai": (
        "splash-Maokai_0.jpg",
        "4376e85285dd399350401437c804d34d6402c24d3460ba2eee4a145c17746c2f",
    ),
    "Milio": (
        "splash-Milio_0.jpg",
        "4258e7a13a4219dbaaa68456c5c97d9dff87743b364cb5edb9a4ab0d1616e541",
    ),
    "Naafiri": (
        "splash-Naafiri_0.jpg",
        "524c388c92e6b1b6339e92c5c66da6e85d6c2e73a64c83c75535e9b32f6a44e1",
    ),
    "Nautilus": (
        "splash-Nautilus_0.jpg",
        "c8389da01975174a6fc486d6930ef7291a16942d6bae55ad24f9bb185d78db9b",
    ),
    "Nidalee": (
        "splash-Nidalee_0.jpg",
        "cfc98ea3da659640fafc624c1fb74ecf91390712675659c8a78aed0466177812",
    ),
    "Nocturne": (
        "splash-Nocturne_0.jpg",
        "d29144f1e79208ee44d43e7a7e8c60356f454f6cce8241ea7acf00e9f96f9167",
    ),
    "Olaf": (
        "splash-Olaf_0.jpg",
        "cfa0ab7498d12855cb9472c3aa345ee517ea4fe34b7ced54520b0f139d30aa8c",
    ),
    "Orianna": (
        "splash-Orianna_0.jpg",
        "349b57723acbe0a4eb9dc4f4dc6706c62a2e994bf31bfa3a4d77ee2507162840",
    ),
    "Ornn": (
        "splash-Ornn_0.jpg",
        "2334b3ac4f3e464dd32ed98de265ac3bd568a8628af484832689c0d07852b1c7",
    ),
    "Pantheon": (
        "splash-Pantheon_0.jpg",
        "1f81ee3dc9a0d86c0a80b197de54b0a7cd59427ddb27a2e80cb3a7e077288d75",
    ),
    "Qiyana": (
        "splash-Qiyana_0.jpg",
        "4cec7ff2e06465964093716cfeefef800208b683369727b5255bf10281d2d485",
    ),
    "Rakan": (
        "splash-Rakan_0.jpg",
        "b0e7ea0bb02dc9605d04301c1d737a63d2797e9f74cfff45cb4661c914eea3ee",
    ),
    "Rek'Sai": (
        "splash-RekSai_0.jpg",
        "d88721d61671de4405cef8f7128e707dec2dde0f2e841680d3c1416041197869",
    ),
    "Renata Glasc": (
        "splash-Renata_0.jpg",
        "15fd9858de9591664e31772617c870ebba7594a84b17be4d22bf648610b53e1d",
    ),
    "Renekton": (
        "splash-Renekton_0.jpg",
        "9293da39c0a0988e6d76d33a27168bebe99cd28f4efca484bcb62e70d0e7dc24",
    ),
    "Rumble": (
        "splash-Rumble_0.jpg",
        "fe79363bd21cae59ffa42827191ef89f2500b9602d4a45782d9e9ca1c270c764",
    ),
    "Ryze": (
        "splash-Ryze_0.jpg",
        "b21432f41a8f642269295fe90d34b036acbd6c063f3a5d9b4a95cebe40799dc7",
    ),
    "Sejuani": (
        "splash-Sejuani_0.jpg",
        "dd657f38314f6e6004cd0ece26f9961faf0c73d7a2790f84bb007fd4c3adaaac",
    ),
    "Seraphine": (
        "splash-Seraphine_0.jpg",
        "e0acdd9acb0b769b82ccb23bb1f40576b18b0b60099a491f2bd3640bf74e1c23",
    ),
    "Shen": (
        "splash-Shen_0.jpg",
        "b44e003444afbf8164f8c0497d650cf67bd12bca4e365ea233c0a71582bd013e",
    ),
    "Sion": (
        "splash-Sion_0.jpg",
        "a776ccf331f6d2071dc58e1415c387f57f41a08a5ed554b8535ffbd07fc662f1",
    ),
    "Skarner": (
        "splash-Skarner_0.jpg",
        "7979985f1496dcf39233e96852626b39f87888d8f892e4f1d68ac61696eacd8d",
    ),
    "Sylas": (
        "splash-Sylas_0.jpg",
        "e6dc6f5db2e8126d38470421bf98b4a46351825e055544266b457a4444b5418a",
    ),
    "Syndra": (
        "splash-Syndra_0.jpg",
        "fc2b498ebf6be1cb5598a0babcda9019de5da51033c3788f38a9c82798f650bd",
    ),
    "Taliyah": (
        "splash-Taliyah_0.jpg",
        "463641a0e9ce32b0363d80345a18e950c93493af63cb9c2a070e60cc74d9f0e8",
    ),
    "Twisted Fate": (
        "splash-TwistedFate_0.jpg",
        "dc9c9d677e2058f1cb1a2f6b57ed2084a8c338ff397f40a63d14a61c8f27869f",
    ),
    "Vi": (
        "splash-Vi_0.jpg",
        "4d667f6eec22916dc8c1e4875caef393de4387aaaaeb0f17e389eddb68c5c21c",
    ),
    "Viktor": (
        "splash-Viktor_0.jpg",
        "16c34243a63c90f961172d59c5abad738283c813b51be71232dcfcc45b767dc4",
    ),
    "Wukong": (
        "splash-MonkeyKing_0.jpg",
        "f62c3bf74d9b83c4a2d1ad1d6c2934fb4632cd07c07b83caa0b76ad84fe2848c",
    ),
    "Xin Zhao": (
        "splash-XinZhao_0.jpg",
        "a71a3c1f429e2e0dba3ecf500bfedf69f5ff7199aef61de6cf0a3e1a0de14e37",
    ),
    "Yorick": (
        "splash-Yorick_0.jpg",
        "89f5ff5dcbfd2122c3614d0d097d0b52a22f354e843f5eb9480a16c4e734947a",
    ),
    "Yunara": (
        "splash-Yunara_0.jpg",
        "f52bfc15c3052a0761a4c2b516a07b3ca7c7a9e453ba1322451f8b7917fd2915",
    ),
}

for name, digest in GALLERY.values():
    FILES[name] = (f"img/champion/splash/{name[7:]}", digest)

for name, digest in STUDIES.values():
    FILES[name] = (f"img/champion/loading/{name}", digest)


def build(cache, fetch, check):
    if cache.resolve().is_relative_to(ROOT):
        raise ValueError("Choose a cache outside this project")
    cache.mkdir(exist_ok=True, parents=True)
    output = ROOT / "metis/public/riot"
    files = {}
    for name, (uri, digest) in FILES.items():
        p = cache / name
        if not p.exists() and fetch:
            with urlopen(
                "https://ddragon.leagueoflegends.com/cdn/" + uri, timeout=30
            ) as f:
                content = f.read(4_000_000)
            if hashlib.sha256(content).hexdigest() != digest:
                raise ValueError(f"Unexpected content at {uri}")
            with p.open("xb") as stream:
                stream.write(content)
        data = p.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Mismatched {name}")
        if name == "champs.json":
            refs = {}
            for c in json.loads(data)["data"].values():
                a = c["image"]
                if a["w"] != 48 or a["h"] != 48 or a["sprite"] not in FILES:
                    raise ValueError("Unexpected sprite layout")
                refs[c["name"]] = [int(a["sprite"][8]), a["x"] // 48, a["y"] // 48]
            if set(refs) != set(CHAMPIONS):
                raise ValueError("Unknown portrait")
            files["index.js"] = (
                "// Display coordinates from Riot Data Dragon "
                + ART
                + ". See tools/riot_assets.py.\n"
                + "export const plates = "
                + json.dumps(
                    refs, sort_keys=True, ensure_ascii=False, separators=(",", ":")
                )
                + "\n"
            ).encode()
        else:
            files["map11.png" if name == MAP + ".png" else name] = data
    files["studies.js"] = (
        "// Unmodified Data Dragon art · see tools/riot_assets.py.\nexport const studies = "
        + json.dumps(
            {name: row[0] for name, row in STUDIES.items()}, separators=(",", ":")
        )
        + "\n"
    ).encode()
    files["gallery.js"] = (
        "// Unmodified Data Dragon art · see tools/riot_assets.py.\nexport const gallery = "
        + json.dumps(
            {name: row[0] for name, row in GALLERY.items()}, separators=(",", ":")
        )
        + "\n"
    ).encode()
    output.mkdir(exist_ok=True)
    for name, data in files.items():
        if check:
            if (output / name).read_bytes() != data:
                raise ValueError(f"Changed file {name}")
        else:
            (output / name).write_bytes(data)
    print(
        f"Verified {len(CHAMPIONS)} portraits, {len(STUDIES)} loading portraits, {len(GALLERY)} splash images and map 11"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--fetch", action="store_true")
    cli.add_argument("--check", action="store_true")
    a = cli.parse_args()
    build(a.directory, a.fetch, a.check)
