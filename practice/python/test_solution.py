import pytest

from gradebook import (
    class_average,
    letter_grade,
    top_student,
)

@pytest.fixture
def student_score():
    return [
        {"name": "Ana", "score": 92},
        {"name": "Ben", "score": 78},
        {"name": "Cai", "score": 82},
    ]

def test_class_average(student_score):
    assert class_average(student_score) == 84.0

def test_top_student(student_score):
    assert top_student(student_score) == "Ana"

@pytest.mark.parametrize("score, expected_letter", [
    (95, "A"),
    (85, "B"),
    (75, "C"),
    (65, "D"),
    (55, "F"),
])
def test_letter_grade(score, expected_letter):
    assert letter_grade(score) == expected_letter