"""The other classical meters (D-0054): their tables beside another project's, with every difference named; the study's two
meters as they were; and the sixteen mnemonic bayts, each of which names its own meter in its first half."""
import json
from pathlib import Path

import pytest
import yaml

from arabic_poetry.verification import identify as I
from arabic_poetry.verification import meter as M
from arabic_poetry.verification import readings as R

HERE = Path(__file__).resolve().parent
THEIRS = json.loads((HERE / "pyarud-2.0.0-meters.json").read_text(encoding="utf-8"))["meters"]
RULES = M.load_all().rules
PROFILE = R.profile_from(yaml.safe_load((HERE.parents[1] / "configs/verification/any-meter.yaml").read_text(encoding="utf-8")), "marks")

# What pyarud allows and these tables do not, by foot of the ḥashw, with the names tradition gives them. Each is rare or called
# ugly in the handbooks, and each would let more wrong readings scan.
KHARM, KHABL, SHAKL = {"101", "1010"}, {"11110"}, {"11101"}
FEET_LEFT_OUT = {
    ("taweel", 0): KHARM, ("mutaqarib", 0): KHARM, ("mutaqarib_majzu", 0): KHARM,                     # the bayt's first letter dropped
    **{(m, i): {"110110", "101110"} for m, i in (("kamil", 0), ("kamil", 1), ("kamil_majzu", 0))},          # waqṣ, khazl
    **{(m, i): {"110101", "110110"} for m, i in (("wafir", 0), ("wafir", 1), ("wafir_majzu", 0))},          # naqṣ, ʿaql
    **{(m, i): KHABL for m, i in (("basit", 0), ("basit", 2), ("basit_mukhalla", 0), ("sari", 0), ("sari", 1), ("munsarih", 0))},
    ("munsarih", 1): {"11101"},                                                                         # khabl of mafʿūlātu
    **{(m, i): SHAKL for m, i in (("ramal", 0), ("ramal", 1), ("ramal_majzu", 0), ("khafif", 0), ("khafif_majzu", 0), ("madid", 0))},
    ("khafif", 1): {"101011", "11011"}, ("mujtathth", 0): {"101011", "11011"},                               # kaff and shakl of mustafʿi lun
}
# Pairs of last feet that pyarud allows beyond these: mostly an ʿarūḍ that takes the ḍarb's form without rhyming with it.
ENDS_LEFT_OUT = {"kamil": 3, "basit": 1, "basit_mukhalla": 2, "kamil_majzu": 6, "hazaj": 3, "ramal": 12, "ramal_majzu": 10, "munsarih": 3,
                 "khafif": 2, "mujtathth": 2, "mutaqarib_majzu": 2, "mudari": 2}


def beats(foot):
    return RULES["feet"][foot]["pattern"]


@pytest.mark.parametrize("entry", list(RULES["meters"]))
def test_no_table_allows_what_the_other_project_does_not_and_what_is_left_out_is_named(entry):
    ours, theirs = RULES["meters"][entry], THEIRS[entry]
    assert len(ours["hashw"]) == len(theirs["sadr"]) == len(theirs["ajuz"])
    for i, foot in enumerate(ours["hashw"]):
        mine = {beats(f) for f in foot}
        for half in ("sadr", "ajuz"):
            assert mine <= set(theirs[half][i]), (entry, half, i)
        assert (set(theirs["sadr"][i]) | set(theirs["ajuz"][i])) - mine == FEET_LEFT_OUT.get((entry, i), set())
    pairs = {(beats(a), beats(d)) for f in ours["families"].values() for a in ours["arud"][f["arud"]]["feet"] for d in ours["darb"][f["darb"]]["feet"]}
    opening = {(d, d) for _, d in pairs}                                              # taṣrīʿ
    assert pairs | opening <= {tuple(x) for x in theirs["ends"]}
    assert len({tuple(x) for x in theirs["ends"]} - pairs - opening) == ENDS_LEFT_OUT.get(entry, 0)


def test_the_studys_two_meters_stay_as_they_are():
    study = M.load()
    assert list(study.rules["meters"]) == ["taweel", "kamil"]
    assert all(M.load_all().rules["meters"][m] == study.rules["meters"][m] for m in ("taweel", "kamil"))
    assert all(M.load_all().sadr[m] == study.sadr[m] and M.load_all().ajuz[m] == study.ajuz[m] for m in ("taweel", "kamil"))


def test_the_second_file_may_add_and_never_change(tmp_path, monkeypatch):
    more = yaml.safe_load(M.MORE.read_text(encoding="utf-8"))
    more["meters"]["taweel"] = more["meters"]["hazaj"]
    path = tmp_path / "more.yaml"
    path.write_text(yaml.safe_dump(more, allow_unicode=True), encoding="utf-8")
    monkeypatch.setattr(M, "MORE", path)
    with pytest.raises(ValueError, match="taweel"):
        M.load_all.__wrapped__()


# The keys of the meters that Ṣafī al-Dīn al-Ḥillī (d. 1349 or 1350) wrote for learners: the first half names the meter, the second is its feet.
KEYS = {
    "taweel": ("طَوِيلٌ لَهُ دُونَ الْبُحُورِ فَضَائِلُ", "فَعُولُنْ مَفَاعِيلُنْ فَعُولُنْ مَفَاعِلُ"),
    "madid": ("لِمَدِيدِ الشِّعْرِ عِنْدِي صِفَاتُ", "فَاعِلَاتُنْ فَاعِلُنْ فَاعِلَاتُ"),
    "basit": ("إِنَّ الْبَسِيطَ لَدَيْهِ يُبْسَطُ الْأَمَلُ", "مُسْتَفْعِلُنْ فَاعِلُنْ مُسْتَفْعِلُنْ فَعِلُ"),
    "wafir": ("بُحُورُ الشِّعْرِ وَافِرُهَا جَمِيلُ", "مُفَاعَلَتُنْ مُفَاعَلَتُنْ فَعُولُ"),
    "kamil": ("كَمَلَ الْجَمَالُ مِنَ الْبُحُورِ الْكَامِلُ", "مُتَفَاعِلُنْ مُتَفَاعِلُنْ مُتَفَاعِلُ"),
    "hazaj": ("عَلَى الْأَهْزَاجِ تَسْهِيلُ", "مَفَاعِيلُنْ مَفَاعِيلُ"),
    "rajaz": ("فِي أَبْحُرِ الْأَرْجَازِ بَحْرٌ يَسْهُلُ", "مُسْتَفْعِلُنْ مُسْتَفْعِلُنْ مُسْتَفْعِلُ"),
    "ramal": ("رَمَلُ الْأَبْحُرِ تَرْوِيهِ الثِّقَاتُ", "فَاعِلَاتُنْ فَاعِلَاتُنْ فَاعِلَاتُ"),
    "sari": ("بَحْرٌ سَرِيعٌ مَا لَهُ سَاحِلُ", "مُسْتَفْعِلُنْ مُسْتَفْعِلُنْ فَاعِلُ"),
    "munsarih": ("مُنْسَرِحٌ فِيهِ يُضْرَبُ الْمَثَلُ", "مُسْتَفْعِلُنْ مَفْعُولَاتُ مُفْتَعِلُ"),
    "khafif": ("يَا خَفِيفًا خَفَّتْ بِهِ الْحَرَكَاتُ", "فَاعِلَاتُنْ مُسْتَفْعِلُنْ فَاعِلَاتُ"),
    "mudari": ("تُعَدُّ الْمُضَارِعَاتُ", "مَفَاعِيلُ فَاعِلَاتُ"),
    "muqtadab": ("اِقْتَضِبْ كَمَا سَأَلُوا", "فَاعِلَاتُ مُفْتَعِلُ"),
    "mujtathth": ("إِنْ جُثَّتِ الْحَرَكَاتُ", "مُسْتَفْعِلُنْ فَاعِلَاتُ"),
    "mutaqarib": ("عَنِ الْمُتَقَارِبِ قَالَ الْخَلِيلُ", "فَعُولُنْ فَعُولُنْ فَعُولُنْ فَعُولُ"),
    "mutadarik": ("حَرَكَاتُ الْمُحْدَثِ تَنْتَقِلُ", "فَعِلُنْ فَعِلُنْ فَعِلُنْ فَعِلُ"),
}


@pytest.mark.parametrize("meter", list(KEYS))
def test_each_key_is_named_the_meter_it_names(meter):
    named = I.meter_of([I.weigh(*KEYS[meter], R.MarksOnly(), PROFILE, True)])
    assert I.base(named[0][0]) == meter


def test_every_meter_of_the_sixteen_has_its_rules():
    assert {I.base(e) for e in RULES["meters"]} == set(KEYS)
