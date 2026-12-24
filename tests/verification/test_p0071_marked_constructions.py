"""P-0071: the verifier misread five constructions in fully marked verse, and failed correct bayts on them. Replayed as
they happened: the seven bayts of Claude's rewrite whose every first-round version failed
(docs/measurements/2026-12-24-claude-edit-3.json), read in Claude's marks alone, and the prosodic writing of each
construction. Four faults: the article's lām written before its proclitic when the alif is unwritten (لِلْحَقِّ),
PW05 and PW13 applied after a proclitic (بِهِ وَالْفَجْرُ، النَّدَى وَالْحَقْلُ، تَوَضَّأَتْ بِالنُّورِ), an alif maqṣūra after
tanwīn counted as a letter (جَنًى), and that lām given a vowel or a sukūn before a sun letter (لِلسَّنَابِلِ)."""
import pytest
import yaml

from arabic_poetry.verification import meter as M
from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R
from arabic_poetry.verification import verifier as V

from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

WRITTEN = [
    (["يَهْمِسُ", "لِلْبُذُورِ"], "يَهْمِسُلِلْبُذُورِ"),                 # was يَهْمِسُلْلِبُذُورِ
    (["قَطْرٍ", "لِلْأَشِعَّةِ"], "قَطْرِنْلِلْأَشِعْعَتِ"),               # was قَطْرِنْلْلِأَشِعْعَتِ
    (["وَلِلْحَقِّ"], "وَلِلْحَقْقِ"),                                     # was لْوَلِحَقْقِ
    (["رَكَضْنَا", "بِهِ", "وَالْفَجْرُ"], "رَكَضْنَابِهِيوَلْفَجْرُ"),     # was رَكَضْنَابِهِوَلْفَجْرُ
    (["بِمَاءِ", "النَّدَى", "وَالْحَقْلُ"], "بِمَاءِنْنَدَىوَلْحَقْلُ"),   # was بِمَاءِنْنَدَوَلْحَقْلُ
    (["فَتَوَضَّأَتْ", "بِالنُّورِ"], "فَتَوَضْضَأَتْبِنْنُورِ"),          # was فَتَوَضْضَأَتِبِنْنُورِ
    (["فَأَحْلَى", "جَنًى", "مَا"], "فَأَحْلَىجَنَنْمَا"),                 # was فَأَحْلَىجَنَنْىمَا
    (["هُدىً", "لِلنَّاسِ"], "هُدَنْلِنْنَاسِ"),                           # tanwīn written on the ى
]
UNCHANGED = [                                    # the rules these faults sat in, where they do apply
    (["فِي", "الْبَيْتِ"], "فِلْبَيْتِ"), (["عَلَى", "الْمَدِينَةِ"], "عَلَلْمَدِينَتِ"), (["مِنْ", "الْبَيْتِ"], "مِنَلْبَيْتِ"),
    (["قَالَتِ", "امْرَأَةٌ"], "قَالَتِمْرَأَتُنْ"), (["لِلنَّاسِ"], "لِنْنَاسِ"), (["أَعْتَابِهِ", "لَا"], "أَعْتَابِهِيلَا"),
]
BAYTS = [                                         # (meter, rawī, the bayt as Claude marked it, the poem's first bayt)
    ("taweel", "د", ("رَكَضْنَا بِهِ وَالْفَجْرُ يَغْسِلُ وَجْهَهُ", "بِمَاءِ النَّدَى وَالْحَقْلُ مِنْ حَوْلِنَا مَهْدُ"), False),
    ("taweel", "ل", ("فَيَا نَفْسُ كُونِي مِثْلَهَا عِنْدَ كُرْبَةٍ", "فَأَحْلَى جَنًى مَا جَاءَ بَعْدَ التَّحَمُّلِ"), False),
    ("kamil", "م", ("سَكَبَ الضِّيَاءَ عَلَى الْمَدِينَةِ بَدْرُهَا", "فَتَوَضَّأَتْ بِالنُّورِ بَعْدَ ظَلَامِ"), True),
    ("kamil", "ع", ("وَالْغَيْثُ يَهْمِسُ لِلْبُذُورِ بِسِرِّهِ", "فَتَكَادُ مِنْ تَحْتِ التُّرَابِ تَسَمَّعُ"), False),
    ("kamil", "ع", ("وَمَضَى الْغَمَامُ عَنِ الرُّبَى فَإِذَا بِهَا", "فِي كُلِّ قَطْرٍ لِلْأَشِعَّةِ مَطْلَعُ"), False),
    ("kamil", "ع", ("وَالْغَيْثُ يَهْمِسُ لِلسَّنَابِلِ سِرَّهُ", "فَتَمِيلُ مِنْ طَرَبٍ إِلَيْهِ وَتَسْمَعُ"), False),
    ("kamil", "س", ("وَتَزَيَّنَتْ شُرُفَاتُ حَارَتِنَا كَمَا", "تَتَزَيَّنُ الْفَتَيَاتُ لِلْأَعْرَاسِ"), False),
]


class MarksOnly:
    """No analyses: every reading comes from the written marks (D-0027), as with Claude's fully marked bayts."""
    profile = "fixture"

    def analyses(self, words, top):
        return [[] for _ in words]


@pytest.mark.parametrize("words,expected", WRITTEN + UNCHANGED)
def test_each_construction_is_written_as_it_is_read(words, expected):
    assert P.write_words(words, P.Junction(True, "short"))[0].text == expected


def test_the_article_lam_after_li_needs_no_mark():
    assert R.fully_marked("لِلسَّنَابِلِ") and not R.expansions("لِلسَّنَابِلِ", 2)


@pytest.mark.parametrize("meter,rawi,bayt,first", BAYTS)
def test_the_rewritten_bayts_that_failed_pass_in_their_own_marks(meter, rawi, bayt, first):
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    v = V.verify([bayt], meter, rawi, MarksOnly(), R.profile_from(cfg, "fixture"), M.load(), starts_poem=first)
    assert (v["meter"]["outcome"], v["rawi"]["outcome"]) == ("pass", "pass")
