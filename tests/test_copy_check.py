"""tools/measurements/copy_check.py finds generated halves that repeat real verse, exactly or within two letters."""
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("copy_check", Path(__file__).resolve().parents[1] / "tools" / "measurements" / "copy_check.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def test_marks_and_spelling_aside_a_half_is_found_exactly_or_near(tmp_path, monkeypatch, capsys):
    corpus = tmp_path / "bayts.jsonl"
    corpus.write_text(json.dumps({"pageid": 7, "bayts": [["قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ",
                                                          "بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ"]]},
                                 ensure_ascii=False) + "\n", encoding="utf-8")
    poems = tmp_path / "poems.jsonl"
    poems.write_text(json.dumps({"request_id": "r", "draw": 0, "prime": [["قفا نبك من ذكرى حبيب ومنزل", "x"]],
                                 "lines": [["قفا نبك من ذكرى حبيب ومنزل", "بسقط اللوى بين الدخول فحومـلي"],
                                           ["كلام جديد لم يقله احد من قبل", "ونهر يسير الى الغيب"]]},
                                ensure_ascii=False) + "\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["copy_check.py", str(poems), str(corpus)])
    C.main()
    counts = json.loads(capsys.readouterr().out)
    assert counts == {"halves": 4, "repeats a half of its prime": 1, "repeats a Wikisource half": 1,
                      "within two letters of a Wikisource half": 1}
    assert C.near("abcdefgh", "abcdefxy") and not C.near("abcdefgh", "abxyzfgh")


def test_a_poem_that_goes_on_with_its_primes_poem_is_caught():
    """P-0060: prime_copy_risk.py must see a model that continues the poem it was primed with: here the muʿallaqa's
    second bayt as the first generated bayt, one half retyped with a letter changed, and a new bayt that is no copy."""
    spec = importlib.util.spec_from_file_location(
        "prime_copy_risk", Path(__file__).resolve().parents[1] / "tools" / "measurements" / "prime_copy_risk.py")
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    source = [["قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ", "بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ"],
              ["فَتُوضِحَ فَالْمِقْرَاةِ لَمْ يَعْفُ رَسْمُهَا", "لِمَا نَسَجَتْهَا مِنْ جَنُوبٍ وَشَمْأَلِ"]]
    corpus, by_length = R.index({1437: source})
    lines = [["فتوضح فالمقراة لم يعف رسمها", "لما نسجتها من جنوب وشمألي"],
             ["كلام جديد لم يقله احد من قبل", "ونهر يسير الى الغيب"]]
    found = R.copies(lines, source, corpus, by_length)
    assert [(h["bayt"], h["half"], h["source poem"][0], h["wikisource"][0]) for h in found] == \
        [(0, "sadr", "exact", "exact"), (0, "ajuz", "near", "near")]
    assert R.copies(lines[1:], source, corpus, by_length) == []
