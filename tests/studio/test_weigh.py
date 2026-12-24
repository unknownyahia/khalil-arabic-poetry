"""«زِن شعرًا» (D-0054): verse a person pastes is weighed in every classical meter. From its marks alone here, so nothing needs
installing; the verse is of Imruʾ al-Qays, Abū Tammām and al-Mutanabbī."""
import json
import re
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import yaml

from arabic_poetry.studio import app as A
from arabic_poetry.verification import readings as R

REPO = Path(__file__).resolve().parents[2]
PROFILE, ANY = (yaml.safe_load((REPO / "configs" / "verification" / f).read_text(encoding="utf-8")) for f in ("personal-two-meter.yaml", "any-meter.yaml"))
MUALLAQA = ("قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ ... بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ\n"
            "فَتُوضِحَ فَالْمِقْرَاةِ لَمْ يَعْفُ رَسْمُهَا ... لِمَا نَسَجَتْهَا مِنْ جَنُوبٍ وَشَمْأَلِ")
WAFIR = ("إِذا غامَرتَ في شَرَفٍ مَرومٍ", "فَلا تَقنَع بِما دونَ النُجومِ")
WAFIR_2 = ("فَطَعمُ المَوتِ في أَمرٍ حَقيرٍ", "كَطَعمِ المَوتِ في أَمرٍ عَظيمِ")


@pytest.fixture(scope="module")
def studio():
    return A.Studio(None, PROFILE, None, R.MarksOnly(), any_cfg=ANY)


def test_verse_is_named_its_meter_and_cut_into_its_feet(studio):
    r = studio.weigh({"text": MUALLAQA})
    assert (r["meter"], r["fits"], r["passed"], r["also"]) == ({"id": "taweel", "of": "taweel", "name": "الطويل"}, True, 2, [])
    assert [f["heard"] for f in r["bayts"][0]["feet"][0]] == ["قِفَانَبْ", "كِمِنْذِكْرَى", "حَبِيبِنْ", "وَمَنْزِلِي"]
    assert [f["name"] for f in r["bayts"][1]["feet"][1]] == ["فعولُ", "مفاعيلن", "فعولن", "مفاعِلن"]


def test_verse_marked_as_editions_mark_it_needs_nothing_but_its_marks(studio):
    """No sukūn, and no vowel before a long one: the habit's reading comes first (P-0086)."""
    r = studio.weigh({"text": "\n".join((*WAFIR, *WAFIR_2))})
    assert r["meter"]["name"] == "الوافر" and r["passed"] == 2 and r["marks_only"]
    assert r["bayts"][0]["shown"] == ["إِذَا غَامَرْتَ فِي شَرَفٍ مَرُومٍ", "فَلَا تَقْنَعْ بِمَا دُونَ النُجُومِ"]


@pytest.mark.parametrize("second,half,word", [
    ((WAFIR_2[0], "كَطَعمِ المَوتِ في أَمرٍ كَبيرٍ عَظيمِ"), "ajuz", "كَبيرٍ"),               # a word too many
    (("فَطَعمُ المَوتِ في شَيءٍ يَسيرٍ جِدّاً", WAFIR_2[1]), "sadr", "جِدّاً"),
    (("فَطَعمُ الحَياةِ في أَمرٍ حَقيرٍ", WAFIR_2[1]), "sadr", "الحَياةِ")])                   # and life where he has death
def test_a_bayt_that_breaks_the_meter_of_the_rest_names_the_word(studio, second, half, word):
    r = studio.weigh({"text": " ... ".join(WAFIR) + "\n" + " ... ".join(second)})
    b = r["bayts"][1]
    assert r["meter"]["name"] == "الوافر" and (r["passed"], b["meter"]) == (1, "fail")
    assert [(x["half"], x["text"]) for x in b["breaks"]] == [(half, word)]


def test_a_bayt_in_another_meter_than_the_rest_is_named_its_own(studio):
    r = studio.weigh({"text": MUALLAQA + "\n" + " ... ".join(WAFIR)})
    assert r["meter"]["name"] == "الطويل" and r["bayts"][2]["other"] == "الوافر" and r["bayts"][2]["meter"] == "fail"


def test_a_single_bayt_that_fits_none_says_which_meter_is_nearest(studio):
    r = studio.weigh({"text": "إِذا غامَرتَ في شَرَفٍ مَرومٍ كَبيرٍ ... فَلا تَقنَع بِما دونَ النُجومِ"})
    assert not r["fits"] and r["meter"]["name"] == "الوافر" and [x["half"] for x in r["bayts"][0]["breaks"]] == ["sadr"]


def test_a_bayt_written_in_one_piece_is_divided(studio):
    r = studio.weigh({"text": MUALLAQA.split("\n")[0].replace(" ... ", " ")})
    assert (r["bayts"][0]["sadr"], r["bayts"][0]["ajuz"]) == tuple(MUALLAQA.split("\n")[0].split(" ... "))
    prose = studio.weigh({"text": "هَذَا كَلَامٌ مُرْسَلٌ لَا وَزْنَ لَهُ وَلَا قَافِيَةَ فِيهِ أَبَدًا"})
    assert prose["bayts"][0]["undivided"] and prose["meter"] is None


def test_a_bayt_divided_a_word_off_is_shown_where_the_meter_divides_it(studio):
    """P-0092, and both pages are told."""
    from arabic_poetry.studio import page
    sadr, ajuz = MUALLAQA.split("\n")[0].split(" ... ")
    first, *rest = ajuz.split()
    typed = f"{sadr} {first} ... {' '.join(rest)}"
    b = studio.weigh({"text": typed})["bayts"][0]
    assert b["meter"] == "pass" and b["moved"] and [h.split()[-1] for h in b["shown"]] == [sadr.split()[-1], rest[-1]]
    assert json.loads(page.weigh(typed))["bayts"][0]["moved"] is True and not studio.weigh({"text": MUALLAQA})["bayts"][0]["moved"]


def test_words_with_no_marks_are_named_where_only_marks_are_read(studio):
    r = studio.weigh({"text": "على قدر أهل العزم تأتي العزائم ... وتأتي على قدر الكرام المكارم"})
    assert r["bayts"][0]["meter"] == "uncertain" and "العزائم" in r["bayts"][0]["unread"] and r["meter"] is None


def test_the_examples_on_the_page_show_what_they_are_there_to_show(studio):
    """One bayt, a line whose halves share a word, and a bayt with a word changed: weighed from their marks alone."""
    listed = re.search(r"var VERSE = (\[\[.*?\]\]);", (REPO / "src/arabic_poetry/studio/static/studio.js").read_text(encoding="utf-8"), re.S).group(1)
    one, crossing, broken = (studio.weigh({"text": text}) for _, text in json.loads(listed))
    assert [r["meter"]["name"] for r in (one, crossing, broken)] == ["البسيط", "الخفيف", "الوافر"]
    assert (one["passed"], crossing["passed"], crossing["bayts"][1]["crossing"]) == (1, 2, True)
    assert broken["passed"] == 1 and [x["text"] for x in broken["bayts"][1]["breaks"]] == ["الْحَيَاةِ"]


def test_a_line_that_two_meters_share_says_so(studio):
    r = studio.weigh({"text": "يَا سَاكِنًا فِي مُهْجَتِي لَا تَبْتَعِدْ ... قَلْبِي عَلَى أَحْبَابِهِ لَا يَصْبِرُ"})
    assert r["meter"]["name"] == "الرجز" and r["also"] == ["الكامل"]


def test_a_poem_that_the_studio_wrote_can_go_to_the_scale(studio):
    """«عدّلها وزِنها» puts a poem in the box as a person would type it, and every poem of the public page is named its own meter there."""
    script = (REPO / "src/arabic_poetry/studio/static/studio.js").read_text(encoding="utf-8")
    press = script[script.index('$("edit").addEventListener'):][:500]
    between, after = re.findall(r'\.join\((".*?")\)', press)[:2]
    poems = json.loads((REPO / "docs/showcase/poems.json").read_text(encoding="utf-8"))
    asked = [(r["meter"][0], p) for r in poems for p in r.get("poems", ())]
    assert len(asked) >= 40
    for meter, p in asked:
        r = studio.weigh({"text": json.loads(after).join(json.loads(between).join(b["halves"]) for b in p["bayts"])})
        assert r["fits"] and r["passed"] == len(p["bayts"]) and meter in (r["meter"]["name"], *r["also"]), p["ar"]


@pytest.mark.parametrize("req", [None, {}, {"text": 5}, {"text": ""}, {"text": "1234 ... ***"}, {"text": "\n".join([MUALLAQA] * 11)}])
def test_what_is_not_verse_or_is_too_much_is_refused(studio, req):
    with pytest.raises(A.Invalid):
        studio.weigh(req)


def test_a_studio_without_the_other_meters_says_so():
    plain = A.Studio(None, PROFILE, None, R.MarksOnly())
    assert plain.options()["weighs"] is None
    with pytest.raises(A.Unavailable):
        plain.weigh({"text": MUALLAQA})


def test_it_is_served_and_does_not_wait_for_a_poem_being_written(studio):
    server = A.serve(studio, port=0, preload=False)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        assert studio.options()["weighs"] == {"bayts": 20, "marks_only": True}
        url = f"http://127.0.0.1:{server.server_address[1]}/api/weigh"
        ask = lambda body: urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=30)
        with studio._busy:                                                      # as while Claude writes
            assert json.load(ask({"text": MUALLAQA}))["meter"]["id"] == "taweel"
        for body, status in (({"text": "."}, 422), ({"text": "ب" * 40000}, 413)):
            with pytest.raises(urllib.error.HTTPError) as e:
                ask(body)
            assert e.value.code == status
    finally:
        server.shutdown()
        server.server_close()
