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
