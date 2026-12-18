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

# Every legal champion can be a final pick in the editable Series room.
GALLERY = {
    "Aatrox": (
        "splash-Aatrox_0.jpg",
        "069063d4b8c378dd7fdb44a1a83e21a6c5c84e4ad45e47ee08e8cfd438a1c3c5",
    ),
    "Ahri": (
        "splash-Ahri_0.jpg",
        "afe0ce6622095ce8a818b68162b88f916ba0e79f7a3621ce7a556ddc21d87770",
    ),
    "Akali": (
        "splash-Akali_0.jpg",
        "b527633cee673efb2c873511f3621f4e6049668556bcc8430585827c3feb775e",
    ),
    "Akshan": (
        "splash-Akshan_0.jpg",
        "35c2b04bc54cfe24a8a726e0beefbde39ee7d53a72c99a1bf8c579c25f22eefb",
    ),
    "Alistar": (
        "splash-Alistar_0.jpg",
        "e745a226b2cb0dd71355ff11b1b131261a5e0d55d6ea5728f9259891f5551dad",
    ),
    "Ambessa": (
        "splash-Ambessa_0.jpg",
        "f02479cd7fbb8849164437098dfd1db3a6f26d070b6f3e1f943b2580cf6bbccf",
    ),
    "Amumu": (
        "splash-Amumu_0.jpg",
        "1a3f8f6171b9c7380fb7948ed1026ae55f5551ec4ceadd8b02cd177f6bfca1cf",
    ),
    "Anivia": (
        "splash-Anivia_0.jpg",
        "3bb8c06be0c164ac22fe05e9a2efe1fa4abe291b4114c25679ef9f0a49b7e674",
    ),
    "Annie": (
        "splash-Annie_0.jpg",
        "edad0269013114402d1d829b42ec052b9f9b8171dea19b1f1624c3ebab9a45f2",
    ),
    "Aphelios": (
        "splash-Aphelios_0.jpg",
        "a5aba47dcb8f66ac8823e3bc345552d028a65c3162dce8d6670c357fef5dd198",
    ),
    "Ashe": (
        "splash-Ashe_0.jpg",
        "2c8ca3fcf121d7c8fe88bfe88f07062ee3a7bbc44674e95e0105d9bacdc09035",
    ),
    "Aurelion Sol": (
        "splash-AurelionSol_0.jpg",
        "01e8ecdcbe5c5a40d8ab812607d44ccdb86f73dff77e600ea6c8bd141d72f9d0",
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
    "Bel'Veth": (
        "splash-Belveth_0.jpg",
        "255ee513034d082a1429e4cc5602e951ac70550455404c1428316dbec9cd1708",
    ),
    "Blitzcrank": (
        "splash-Blitzcrank_0.jpg",
        "1435d499f6de01bf87d21fdc1c226e15366306094516fba53fb91e2f2db7c035",
    ),
    "Brand": (
        "splash-Brand_0.jpg",
        "da94361eab440d569f2f4eb53a7b49ee8475cd7c30f0c2685295365e6d5b82bf",
    ),
    "Braum": (
        "splash-Braum_0.jpg",
        "4c95367a56935afcc355fa89aca3c1d081765e098625b898091e683dc9429bd8",
    ),
    "Briar": (
        "splash-Briar_0.jpg",
        "d5a179d7c908e5bf077bb1ee017813dacbdf015ec2dd357d3d6a08af98a5fd4c",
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
    "Cho'Gath": (
        "splash-Chogath_0.jpg",
        "af0bdfab88b9bcd0d63b2ec858b89d1a78afbb1400085b7fe23014ab95df6043",
    ),
    "Corki": (
        "splash-Corki_0.jpg",
        "ea9901fda6ca9d4d59f40a31db5c4958b5643ea1a02c4a039f7e314f048bfc04",
    ),
    "Darius": (
        "splash-Darius_0.jpg",
        "2a9b1bc256b33710bd7251df62ab069e2f979b7ef25506c6a04432617b26510a",
    ),
    "Diana": (
        "splash-Diana_0.jpg",
        "871e44fea5297fa08bf079f7f64f8838d73c16775343a39030a257599b7641eb",
    ),
    "Dr. Mundo": (
        "splash-DrMundo_0.jpg",
        "2f3e387eb8c4594063289bfa15a603bdbcd53f54b16ede68f269d2e0a2b1040a",
    ),
    "Draven": (
        "splash-Draven_0.jpg",
        "ec23393b57a27244cad8d2aafe210d04d32e3174bea3932526a2962da81c2446",
    ),
    "Ekko": (
        "splash-Ekko_0.jpg",
        "9616673dc514f56126bf6fc6ad96f5a74791bbd9e131b014750bb81e3a531378",
    ),
    "Elise": (
        "splash-Elise_0.jpg",
        "54302dfdd11794d2977eca04dd7fa58a2ff4b0fd0e22bb70d7b5d52584e52b84",
    ),
    "Evelynn": (
        "splash-Evelynn_0.jpg",
        "bbcfea1c083aaa97870f25b9288bcc090ad11fc2b60a091e5a8d9817100f230e",
    ),
    "Ezreal": (
        "splash-Ezreal_0.jpg",
        "447e6acac61e08312324c4c07c59cb9352bfe9637af60807697d62ee6fe9d33c",
    ),
    "Fiddlesticks": (
        "splash-Fiddlesticks_0.jpg",
        "e15be9714a259cfda89a6ac4b80694175d88829c49abcb983f39dd0dd23e1605",
    ),
    "Fiora": (
        "splash-Fiora_0.jpg",
        "f467848704476308035a224c9b3765ada22ea89f301b2509eb317721d708240c",
    ),
    "Fizz": (
        "splash-Fizz_0.jpg",
        "f0b256009653bb1f1cecd596b15019d79320c9f1556dbe3d671429d473fcd21a",
    ),
    "Galio": (
        "splash-Galio_0.jpg",
        "3c1e6e34de3789c5757c2f2e4b9d7a4b6685cfbb5e9c85aebcf9f7d77bb8c940",
    ),
    "Gangplank": (
        "splash-Gangplank_0.jpg",
        "91f16753b7821f7ae36d1f428bffcf1ce0ffd6bf80c92f034a3410e70fee9d35",
    ),
    "Garen": (
        "splash-Garen_0.jpg",
        "b3b793811a9df402434dc5250d1f9d4c9b7fe0931412d2a719feaed1e283974e",
    ),
    "Gnar": (
        "splash-Gnar_0.jpg",
        "a0cd03f10ea4bd399e7a0f595bbf70a32ff7486a6506b8fa46b58335f9a50a84",
    ),
    "Gragas": (
        "splash-Gragas_0.jpg",
        "0c35caed01c2b995656c4db5bffa34aeca9b8f304b48819a6d4808967587e043",
    ),
    "Graves": (
        "splash-Graves_0.jpg",
        "5378da561dc5b054deaeba75054fcc225dfb3c588f221be5b2d671a1edcde2ac",
    ),
    "Gwen": (
        "splash-Gwen_0.jpg",
        "7abdd112d3af8f760cf85a14fbbb9a8507a3094716f96726184b50351b687701",
    ),
    "Hecarim": (
        "splash-Hecarim_0.jpg",
        "8323b165204c6326cba36912a260b043519d9fe95010a4323da3c1c50bcfe9a7",
    ),
    "Heimerdinger": (
        "splash-Heimerdinger_0.jpg",
        "392e0c0d3e8bfa9d6a525fb8e7810dff634688c73140d2e0999960030b3faa4c",
    ),
    "Hwei": (
        "splash-Hwei_0.jpg",
        "88af2b57c77b17c28839b1d23d4f78bd1e7a9aec6bb5469c097ae78172da6e2b",
    ),
    "Illaoi": (
        "splash-Illaoi_0.jpg",
        "f1814ff221910bc65627c26869ed95332820ff7967b351b6cc48ccd22589cedc",
    ),
    "Irelia": (
        "splash-Irelia_0.jpg",
        "65a750a4372f2998a8d95887b5ae5ccdca1fd0fe7cd39c50861200f490f5102d",
    ),
    "Ivern": (
        "splash-Ivern_0.jpg",
        "93844439a5cb2d3efbdc0ffb51d8796cedf70e3fbc808e621abad467d766ec9e",
    ),
    "Janna": (
        "splash-Janna_0.jpg",
        "3ed931f0ae4c68f7838d504e9a5bb4bece01419116de96667e22c002f4cb68de",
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
    "Jinx": (
        "splash-Jinx_0.jpg",
        "95e7c9c71438f78e18b146aec29f7c8c183a24e01c42b00619e15daa0954f63a",
    ),
    "K'Sante": (
        "splash-KSante_0.jpg",
        "1c20b44cf1b352e38114ee507bcb072c0d478b58b4060f27730e550258fdccc8",
    ),
    "Kai'Sa": (
        "splash-Kaisa_0.jpg",
        "05bc2fe17c4d512b55737ac96c4d7945ea171dd58604ae1af74f989efed8fd45",
    ),
    "Kalista": (
        "splash-Kalista_0.jpg",
        "513aa68398ca94e8153ebb9b0c717666eb24973e0d1ba1ced3c8dd61674d396e",
    ),
    "Karma": (
        "splash-Karma_0.jpg",
        "2c4310880f404da8da7a9199759ea5dc0609ed44aed47153f7c2bfc2b9ce2f62",
    ),
    "Karthus": (
        "splash-Karthus_0.jpg",
        "0b304d9e6510357b649f06ea8301f1bc77803be6edb65c90c1530a3a09e5491d",
    ),
    "Kassadin": (
        "splash-Kassadin_0.jpg",
        "4380a4a8093a14790ac74fb91c93126e6eb05c7f967f33e83efebd59e8c801ad",
    ),
    "Katarina": (
        "splash-Katarina_0.jpg",
        "cc1250dc034e5152ba036747ea0a6ba763c2e997f03633fbdba73ec6bd19976d",
    ),
    "Kayle": (
        "splash-Kayle_0.jpg",
        "48787df2b3aa2acfcf94ca17c5c9c2c288f624656389f2f8736177713971e51c",
    ),
    "Kayn": (
        "splash-Kayn_0.jpg",
        "047c07049bbf9568841103f552549f1b731cf69cb9c6377da30fc6e5d436352f",
    ),
    "Kennen": (
        "splash-Kennen_0.jpg",
        "baed35b94968d3bcc5929cc737872fc3915f0e97cb1dff533ba49d2f97c8af00",
    ),
    "Kha'Zix": (
        "splash-Khazix_0.jpg",
        "b371ce8baeb502007cfad109ee579b260dee8cec687e3306cf930d839fec58a0",
    ),
    "Kindred": (
        "splash-Kindred_0.jpg",
        "cb0b36fdf6cb60d20502cf749dfcf0352c3e4c6d2be92ae47235a07b07d148f0",
    ),
    "Kled": (
        "splash-Kled_0.jpg",
        "2f72d09fda3f78332cf4d6c0e551091e43402427134eb5d27594f856a643ba2b",
    ),
    "Kog'Maw": (
        "splash-KogMaw_0.jpg",
        "8ce32306a9a8dfa882fa75108788d66e15f5778631dcb307c4e706c56e4a6f92",
    ),
    "LeBlanc": (
        "splash-Leblanc_0.jpg",
        "b64053d7f5ec393b96e8af29293a4f1e685adbbd686f85dbcccc5fddef082238",
    ),
    "Lee Sin": (
        "splash-LeeSin_0.jpg",
        "11b9ba21ed6863f2367f1adc85b8dee8c77c4cc781fc65d144fa7ccbbc72b353",
    ),
    "Leona": (
        "splash-Leona_0.jpg",
        "ea02ae22bdcd1bd5ea8e8b968117e9c897a4bdc9a9992f971d42a7cccb3a5b63",
    ),
    "Lillia": (
        "splash-Lillia_0.jpg",
        "b1d01d458b212fd6a977fc9d7d82f7e5f0797347634d0ee501f646b529d2b30d",
    ),
    "Lissandra": (
        "splash-Lissandra_0.jpg",
        "68d8f0ba2523c8283a1ef1829545ebc704382d12e0660e05010678e7cb6eb831",
    ),
    "Locke": (
        "splash-Locke_0.jpg",
        "b4232dc123c790947b01935fc326ef3c2aa026ca7c5b67c3a198ea1a9b26cdc1",
    ),
    "Lucian": (
        "splash-Lucian_0.jpg",
        "30da4f47729e3d2405d05e2527fe69d896092b664645614af653da462ff389f3",
    ),
    "Lulu": (
        "splash-Lulu_0.jpg",
        "0fa34d37da9d6a97a2f9c095716dfa1b4c8b98ecdb9369c3bebe1e1847000a1d",
    ),
    "Lux": (
        "splash-Lux_0.jpg",
        "d148fbcd3985d2f46f928a6ec65cca3c4f3d088692926cb5004352de73636e2e",
    ),
    "Malphite": (
        "splash-Malphite_0.jpg",
        "5448c1abac884e1ebb19dc01495524ebd7fcaa14f6dfb09c81deea6c2f942c6c",
    ),
    "Malzahar": (
        "splash-Malzahar_0.jpg",
        "c7f5e9bbb73740bd6953d8052cbd8116e1dfd9a33a900e135a52d31470b6a01b",
    ),
    "Maokai": (
        "splash-Maokai_0.jpg",
        "4376e85285dd399350401437c804d34d6402c24d3460ba2eee4a145c17746c2f",
    ),
    "Master Yi": (
        "splash-MasterYi_0.jpg",
        "bf7678dc3b32abfd06bb5810274959e88d59234f7da0573ff67f3e864944a42f",
    ),
    "Mel": (
        "splash-Mel_0.jpg",
        "5f475967a4fbc9c0d50994a06c3d8e9ce602e05d0b408b69177b1d6455f39ab8",
    ),
    "Milio": (
        "splash-Milio_0.jpg",
        "4258e7a13a4219dbaaa68456c5c97d9dff87743b364cb5edb9a4ab0d1616e541",
    ),
    "Miss Fortune": (
        "splash-MissFortune_0.jpg",
        "eeca480ba75f5a6821c416ece01223721e9c27db5492b47ff3cdcfb19a0e2824",
    ),
    "Mordekaiser": (
        "splash-Mordekaiser_0.jpg",
        "d771ebd1b685d5a4f7af064f883ba9694782bc3eca37935e321d41e6e9e84db5",
    ),
    "Morgana": (
        "splash-Morgana_0.jpg",
        "55863e2e8ac8293de013d2e8b622821d0b2ecf4920fa6001965d8a46f391b75f",
    ),
    "Naafiri": (
        "splash-Naafiri_0.jpg",
        "524c388c92e6b1b6339e92c5c66da6e85d6c2e73a64c83c75535e9b32f6a44e1",
    ),
    "Nami": (
        "splash-Nami_0.jpg",
        "b4226eb7ff4886274e9bf85d9528675ad5c548cf4b968958d716d553e160af2e",
    ),
    "Nasus": (
        "splash-Nasus_0.jpg",
        "b129e396c48a872fcfcc8b8bc6c75b39a7b508c07d4f58e34de840adc3247fbd",
    ),
    "Nautilus": (
        "splash-Nautilus_0.jpg",
        "c8389da01975174a6fc486d6930ef7291a16942d6bae55ad24f9bb185d78db9b",
    ),
    "Neeko": (
        "splash-Neeko_0.jpg",
        "b559eed6f15d5d0e1a03b3fbb8ed5fa8acfe82289f285e9f826abf226b951a3e",
    ),
    "Nidalee": (
        "splash-Nidalee_0.jpg",
        "cfc98ea3da659640fafc624c1fb74ecf91390712675659c8a78aed0466177812",
    ),
    "Nilah": (
        "splash-Nilah_0.jpg",
        "1c094cdc52c0b0a16fe4424207cc5d3cf10d9b14d526b8db87ecb895e74bc868",
    ),
    "Nocturne": (
        "splash-Nocturne_0.jpg",
        "d29144f1e79208ee44d43e7a7e8c60356f454f6cce8241ea7acf00e9f96f9167",
    ),
    "Nunu & Willump": (
        "splash-Nunu_0.jpg",
        "762f6d410132317c0c285bcf2a0db07c643db8bb34e0e54e70c220d9253f2171",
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
    "Poppy": (
        "splash-Poppy_0.jpg",
        "e8ca3e0093cbd07d2f1461ed9b453b8352e33cdd2ce8b4fa11569bb44dc4300e",
    ),
    "Pyke": (
        "splash-Pyke_0.jpg",
        "9bdf1e03a9bf37cc12cb748a2062a33b27a259d65d104231b5ea83bc3520b1c1",
    ),
    "Qiyana": (
        "splash-Qiyana_0.jpg",
        "4cec7ff2e06465964093716cfeefef800208b683369727b5255bf10281d2d485",
    ),
    "Quinn": (
        "splash-Quinn_0.jpg",
        "0e439de3b3ae02b0f7af247892e48d668fa4fb6c625eb6432c836f9242672e4c",
    ),
    "Rakan": (
        "splash-Rakan_0.jpg",
        "b0e7ea0bb02dc9605d04301c1d737a63d2797e9f74cfff45cb4661c914eea3ee",
    ),
    "Rammus": (
        "splash-Rammus_0.jpg",
        "9ab8971bdd24bfed322a71cbf0e7a123e573cf73710dbbd5a4209a944f47ea31",
    ),
    "Rek'Sai": (
        "splash-RekSai_0.jpg",
        "d88721d61671de4405cef8f7128e707dec2dde0f2e841680d3c1416041197869",
    ),
    "Rell": (
        "splash-Rell_0.jpg",
        "0007284208b047f9e4be441038da8082eb4b7fa4062942477edc360266433180",
    ),
    "Renata Glasc": (
        "splash-Renata_0.jpg",
        "15fd9858de9591664e31772617c870ebba7594a84b17be4d22bf648610b53e1d",
    ),
    "Renekton": (
        "splash-Renekton_0.jpg",
        "9293da39c0a0988e6d76d33a27168bebe99cd28f4efca484bcb62e70d0e7dc24",
    ),
    "Rengar": (
        "splash-Rengar_0.jpg",
        "f1b3bb3302fb417069dbfe05164d040604fc4cc83b90cd7b08bdebc25af784bb",
    ),
    "Riven": (
        "splash-Riven_0.jpg",
        "0aede092bcf78a6e65b72ee872e49d0413b1a678848ea9a193809bd75da63001",
    ),
    "Rumble": (
        "splash-Rumble_0.jpg",
        "fe79363bd21cae59ffa42827191ef89f2500b9602d4a45782d9e9ca1c270c764",
    ),
    "Ryze": (
        "splash-Ryze_0.jpg",
        "b21432f41a8f642269295fe90d34b036acbd6c063f3a5d9b4a95cebe40799dc7",
    ),
    "Samira": (
        "splash-Samira_0.jpg",
        "9d4f8bfeb4dc9d69e4a30c250afbbc81ad4b3ada5bd391d7d4dc1a3b0c9e518f",
    ),
    "Sejuani": (
        "splash-Sejuani_0.jpg",
        "dd657f38314f6e6004cd0ece26f9961faf0c73d7a2790f84bb007fd4c3adaaac",
    ),
    "Senna": (
        "splash-Senna_0.jpg",
        "d3f4367a2f5f784011bd5412cc72196638c28675714da0fd957aff8316881811",
    ),
    "Seraphine": (
        "splash-Seraphine_0.jpg",
        "e0acdd9acb0b769b82ccb23bb1f40576b18b0b60099a491f2bd3640bf74e1c23",
    ),
    "Sett": (
        "splash-Sett_0.jpg",
        "f4705b3030c094092ae5df61f9a2fdb558732a1b8fee327d7d2596898f90c09a",
    ),
    "Shaco": (
        "splash-Shaco_0.jpg",
        "2b495743aa12041b0c0c0ff0d46abe735d4eb640e7f23fc84fa6337567b13b79",
    ),
    "Shen": (
        "splash-Shen_0.jpg",
        "b44e003444afbf8164f8c0497d650cf67bd12bca4e365ea233c0a71582bd013e",
    ),
    "Shyvana": (
        "splash-Shyvana_0.jpg",
        "43c84f6bdbcf826976ee6ff826707dcc55c2d02ab7f92e62ce19f23da34bbc03",
    ),
    "Singed": (
        "splash-Singed_0.jpg",
        "e65ff0089bf9c6d742726f318e28a94022f5f4379a48d6c6140fa506fa54ae82",
    ),
    "Sion": (
        "splash-Sion_0.jpg",
        "a776ccf331f6d2071dc58e1415c387f57f41a08a5ed554b8535ffbd07fc662f1",
    ),
    "Sivir": (
        "splash-Sivir_0.jpg",
        "658632b38da4ff294c65e2fd2d25ac1ece17d441e1460bdd99566f1d88b73c27",
    ),
    "Skarner": (
        "splash-Skarner_0.jpg",
        "7979985f1496dcf39233e96852626b39f87888d8f892e4f1d68ac61696eacd8d",
    ),
    "Smolder": (
        "splash-Smolder_0.jpg",
        "ff0ac87e4551f80128dd22d981b1c9820d55aa23aeff70b7fbfa6bf1b0b75309",
    ),
    "Sona": (
        "splash-Sona_0.jpg",
        "424d67c9774215bd28c1c64031889dd0a65c5ad26b581c4bb9e2949588f0431e",
    ),
    "Soraka": (
        "splash-Soraka_0.jpg",
        "e36a257ef5e9a5638e29583a48d7a7d0284ab999b866d8f6fd9c85fda7863c38",
    ),
    "Swain": (
        "splash-Swain_0.jpg",
        "7621c65d738075ba06af87ef3b7f080b6d1ecfe1976503ff10d3d18ba65efe66",
    ),
    "Sylas": (
        "splash-Sylas_0.jpg",
        "e6dc6f5db2e8126d38470421bf98b4a46351825e055544266b457a4444b5418a",
    ),
    "Syndra": (
        "splash-Syndra_0.jpg",
        "fc2b498ebf6be1cb5598a0babcda9019de5da51033c3788f38a9c82798f650bd",
    ),
    "Tahm Kench": (
        "splash-TahmKench_0.jpg",
        "a0f08c48e4bea96188a70a2638b19690fadd9b1245610ad98d88cda773239d85",
    ),
    "Taliyah": (
        "splash-Taliyah_0.jpg",
        "463641a0e9ce32b0363d80345a18e950c93493af63cb9c2a070e60cc74d9f0e8",
    ),
    "Talon": (
        "splash-Talon_0.jpg",
        "16c72ecec0e106f0247b45ab2ce255909e56cb1769ad88244214acd45c13f3a7",
    ),
    "Taric": (
        "splash-Taric_0.jpg",
        "b6e6b9ae8317d928acea3be57a52007d4a4cce98d09fda6d2ca141c6791e239d",
    ),
    "Teemo": (
        "splash-Teemo_0.jpg",
        "ccbd5868043975e803b2d4b057d04473bfd810ae133712d9c19f0e28aa221cbd",
    ),
    "Thresh": (
        "splash-Thresh_0.jpg",
        "5dfe7df611da30e4ce758715d09393c1c460b775ea49efe9e8156ed3d635d679",
    ),
    "Tristana": (
        "splash-Tristana_0.jpg",
        "0e351504c40c03baafc2e7bd84f7a295a1259bec1ec0fb4142bf4c34c6c2be02",
    ),
    "Trundle": (
        "splash-Trundle_0.jpg",
        "6b637904cb6f2565f2502c2d8de1ab689ed993f6879faab7d9174cf5c1fe0b7b",
    ),
    "Tryndamere": (
        "splash-Tryndamere_0.jpg",
        "f9a1558368ff875e23359bda641ffa4556ebea7ad82c3065aa60391ba1a7a71a",
    ),
    "Twisted Fate": (
        "splash-TwistedFate_0.jpg",
        "dc9c9d677e2058f1cb1a2f6b57ed2084a8c338ff397f40a63d14a61c8f27869f",
    ),
    "Twitch": (
        "splash-Twitch_0.jpg",
        "a22e8a7a84c191c1b96fef8f8a5e3c2a4dc979cfd2a5b37a9132c903de9197ef",
    ),
    "Udyr": (
        "splash-Udyr_0.jpg",
        "02955c8dd9a7639b1d3219cd1c5347a793e9351872da8ef032fd6bbd6b79906d",
    ),
    "Urgot": (
        "splash-Urgot_0.jpg",
        "8ffbd0b3bbfac4ab94bb36139a900e3c1f2994fa1169b613a8592b5f7e1b0a78",
    ),
    "Varus": (
        "splash-Varus_0.jpg",
        "0a4198985bfa7b68c88a74fa4b59723ce84c700026b75b0556d5f937617fe67a",
    ),
    "Vayne": (
        "splash-Vayne_0.jpg",
        "2d4afc90d4470e9b0f3d7d4a600415a4e10eb8a1fb5508afca17689d64193c78",
    ),
    "Veigar": (
        "splash-Veigar_0.jpg",
        "6bdcf02b9b5898cf2cfb30ee39b03379c58c59d1e2f018c0ffdc3e4ee87d2365",
    ),
    "Vel'Koz": (
        "splash-Velkoz_0.jpg",
        "9df27202fa3618f1e3a69b0613a696558c73792e85c7fb135bda6278684c6bf0",
    ),
    "Vex": (
        "splash-Vex_0.jpg",
        "7dfbcb446f84be83ca2e412532cf1ccb379dddd41800cd8432f96fd5e5c4dd52",
    ),
    "Vi": (
        "splash-Vi_0.jpg",
        "4d667f6eec22916dc8c1e4875caef393de4387aaaaeb0f17e389eddb68c5c21c",
    ),
    "Viego": (
        "splash-Viego_0.jpg",
        "d2cef19dd877388d55ac0c6ca21c8241f51f90173367f224780b7c621d2c1a42",
    ),
    "Viktor": (
        "splash-Viktor_0.jpg",
        "16c34243a63c90f961172d59c5abad738283c813b51be71232dcfcc45b767dc4",
    ),
    "Vladimir": (
        "splash-Vladimir_0.jpg",
        "170be067b108e75211ca45fa776291d3c2c3739d568f347151d00e5cbd4a6640",
    ),
    "Volibear": (
        "splash-Volibear_0.jpg",
        "288f5611bea77372074a071cfd66c8218d3a128e86035925615154880f1124f2",
    ),
    "Warwick": (
        "splash-Warwick_0.jpg",
        "410be6f3907c456b791c9a25afe1dd55e539a59e9313f79d00836f2ea4dac4a7",
    ),
    "Wukong": (
        "splash-MonkeyKing_0.jpg",
        "f62c3bf74d9b83c4a2d1ad1d6c2934fb4632cd07c07b83caa0b76ad84fe2848c",
    ),
    "Xayah": (
        "splash-Xayah_0.jpg",
        "905f6332a9d430c93e2f795a1a836b442d6db79c0b5b4d382d9fb4ecb3b226d1",
    ),
    "Xerath": (
        "splash-Xerath_0.jpg",
        "f734c034c70525e344d32b1dba90788f8c23305ebf62086652eaa06bb2a70b4b",
    ),
    "Xin Zhao": (
        "splash-XinZhao_0.jpg",
        "a71a3c1f429e2e0dba3ecf500bfedf69f5ff7199aef61de6cf0a3e1a0de14e37",
    ),
    "Yasuo": (
        "splash-Yasuo_0.jpg",
        "cac3ce1512147ce1ee5907d3e87c6d687d8f8f3336d6876f9bf39190a3528f76",
    ),
    "Yone": (
        "splash-Yone_0.jpg",
        "4228de8d31b3930e27e80b48798ce55c98b8611e5154331bb4d7d18851ae56bb",
    ),
    "Yorick": (
        "splash-Yorick_0.jpg",
        "89f5ff5dcbfd2122c3614d0d097d0b52a22f354e843f5eb9480a16c4e734947a",
    ),
    "Yunara": (
        "splash-Yunara_0.jpg",
        "f52bfc15c3052a0761a4c2b516a07b3ca7c7a9e453ba1322451f8b7917fd2915",
    ),
    "Yuumi": (
        "splash-Yuumi_0.jpg",
        "5a5fb840486692307c5e3e204ee6e910faa2dcc6a3800dfdafa164e28a6ff551",
    ),
    "Zaahen": (
        "splash-Zaahen_0.jpg",
        "8f74d4c3c0acd7659d9f01fe46def22f049f9e4562a985800c41df1d98fc560e",
    ),
    "Zac": (
        "splash-Zac_0.jpg",
        "c3c7d4e23ee382c1b88d0f5865cfdc252b6c7d15834823eaa977cd27086cbeed",
    ),
    "Zed": (
        "splash-Zed_0.jpg",
        "41ada61718f10afa0a2bdc06b19de0f1d501724ec56584cddf9bba000cbb3ef5",
    ),
    "Zeri": (
        "splash-Zeri_0.jpg",
        "7bf60af6cc692bc505dbb03f5df1ced08cc234292b81071c206edae560ac9c4c",
    ),
    "Ziggs": (
        "splash-Ziggs_0.jpg",
        "305d37e437af1b246b91efa6bf6b955cfd93b791b2e7eeadd77b46360b159f24",
    ),
    "Zilean": (
        "splash-Zilean_0.jpg",
        "af1032a3460263d46c4221086b363506addf4392d04e5cd2a3169a321f6212c7",
    ),
    "Zoe": (
        "splash-Zoe_0.jpg",
        "b26d8a2c4e8ac84efb8752f8b372bd7575f3116db7de9f361ce21f3e378d7497",
    ),
    "Zyra": (
        "splash-Zyra_0.jpg",
        "fb4e582609c6486f14d07fb09739413561c3fec095377217bba3ad20195cae35",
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
