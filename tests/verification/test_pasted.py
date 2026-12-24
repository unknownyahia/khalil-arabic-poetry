"""Verse as people paste it (D-0054). The bayts are of Imruʾ al-Qays's muʿallaqa."""
import pytest

from arabic_poetry.verification import pasted

A, B = "قفا نبك من ذكرى حبيب ومنزل", "بسقط اللوى بين الدخول فحومل"
C, D = "فتوضح فالمقراة لم يعف رسمها", "لما نسجتها من جنوب وشمأل"


@pytest.mark.parametrize("between", [" ... ", "…", " ** ", "*", " || ", " | ", " # ", "\t", "      ", " / ", " ⁂ ", " — ", " -- ", "ــــــ", " = ", " ۞ "])
def test_a_bayt_on_a_line_with_something_between_its_halves(between):
    assert pasted.bayts(f"{A}{between}{B}\n{C}{between}{D}") == [(A, B), (C, D)]


def test_each_half_on_a_line_of_its_own():
    assert pasted.bayts(f"{A}\n{B}\n\n{C}\n      {D}\n") == [(A, B), (C, D)]
    assert pasted.bayts(f"{A}\n{B}\n{C}") == [(A, B), (C, None)]


def test_a_bayt_written_in_one_piece_is_not_paired_with_its_neighbour():
    assert pasted.bayts(f"{A} {B}\n{C} {D}") == [(f"{A} {B}", None), (f"{C} {D}", None)]


def test_numbers_and_characters_that_do_not_show_are_dropped():
    assert pasted.bayts(f"١- {A} ... {B}\r\n2. {C}\u200f ... \u200e{D}") == [(A, B), (C, D)]
    assert pasted.bayts("امرؤ القيس:\n\n***\n1234\n") == [("امرؤ القيس:", None)] and pasted.bayts("  \n") == []


def test_four_halves_on_one_line_are_two_bayts():
    assert pasted.bayts(f"{A} * {B} * {C} * {D}") == [(A, B), (C, D)]


def test_marks_stay_as_they_are():
    marked = "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ", "بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ"
    assert pasted.bayts(" ... ".join(marked)) == [marked] and pasted.bayts("\n".join(marked)) == [marked]
