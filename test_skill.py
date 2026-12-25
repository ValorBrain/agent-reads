import pathlib
import unittest

HERE = pathlib.Path(__file__).resolve().parent


class Skill(unittest.TestCase):
    def test_the_skill_carries_the_same_scripts(self):
        """An installed skill has only its own folder, so the scripts are there twice."""
        for name in ("reads.py", "tryline.py"):
            inside = HERE / "skills" / "skill-not-triggering" / "scripts" / name
            self.assertEqual(inside.read_bytes(), (HERE / name).read_bytes(), f"run: cp {name} skills/skill-not-triggering/scripts/")


if __name__ == "__main__":
    unittest.main()
