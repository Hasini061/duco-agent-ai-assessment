
from pathlib import Path

from agents.intake_agent import build_demo_intake
from agents.letter_agent import generate_all_letters


def test_letter_generation():

    intake = build_demo_intake()

    letters = generate_all_letters(intake)

    assert len(letters) == 4

    for letter in letters:
        path = Path(letter)

        assert path.exists()
        assert path.stat().st_size > 0
        assert path.suffix == ".pdf"

        print("Generated:", path.name)
        print("Size:", path.stat().st_size, "bytes")

    print("\nAll four letters generated successfully!")


if __name__ == "__main__":
    test_letter_generation()
