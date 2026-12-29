"""The instructions given to the agents agree with what the script accepts."""

import json
import os
import re
import unittest

from test_grid import GridFixture

import catalog
import grid
from test_ledger import ledger

SKILL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "exclusion-exploration")


def text_of(*path):
    with open(os.path.join(SKILL, *path), encoding="utf-8") as handle:
        return handle.read()


class TestPrompts(GridFixture):

    def test_the_example_of_the_checker_is_accepted(self):
        prompt = text_of("prompts", "checker.md")
        example = json.loads(re.search(r"```json\n(.*?)```", prompt, re.S).group(1))
        state = self.state()
        state["grid"]["criteria"] = [["new", "?"], ["<name 2>", "?"], ["<name 3>", "?"]]
        card = {"family": "Money", "label": "x", "why": "y"}
        self.assertEqual([grid.shape_problem(state, dict(card, **c)) for c in example["checks"]], [None] * 4)
        self.assertEqual([grid.decide(state, c) for c in example["checks"]],
                         ["KEEP", "KEEP", "<NAME 2>", "DUP"])

    def test_the_checker_is_told_every_answer_the_script_knows(self):
        prompt = text_of("prompts", "checker.md")
        for word in (*grid.HOW, *grid.KNOWN, *grid.CHECK_STATUSES, "closest", "shows", "recognised"):
            self.assertRegex(prompt, rf"`{word}\b", word)
        for number in (*grid.CARD.values(), grid.SHOWS_SIZE):
            self.assertIn(str(number), prompt)

    def test_the_example_of_the_agent_is_read(self):
        example = re.search(r"```\n(# Round.*?)```", text_of("prompts", "draw.md"), re.S).group(1)
        draw = grid.parse_draw(example.replace("<ROUND>", "01").replace(
            "<lines read>/<total lines of exclusions.md>", "9/9"), [])
        self.assertEqual((len(draw["entries"]), draw["list_read"]), (1, (9, 9)))
        self.assertEqual(set(draw["entries"][0]), {"id", "label", *grid.FIELDS.values()} - {"item"})

    def test_the_example_of_the_witness_is_read(self):
        prompt = text_of("prompts", "witness.md")
        example = re.search(r"```\n(# Round.*?)```", prompt, re.S).group(1).replace("<ROUND>", "01")
        draw = grid.parse_draw(example, [])
        self.assertEqual((len(draw["entries"]), draw["list_read"], draw["seen"]), (1, None, False))
        for name in ("exclusions.md", "items.md", "list.txt", "grid.html", "state.json", "log.md"):
            self.assertIn(f"`{name}`", prompt)
        for number in grid.CARD.values():
            self.assertIn(str(number), prompt)

    def test_the_example_of_the_illustrator_uses_the_right_frame(self):
        prompt = text_of("prompts", "illustrate.md")
        self.assertIn(f'viewBox="{catalog.VIEW_BOX}"', prompt)

    def test_the_skill_names_every_action_and_file(self):
        skill = text_of("SKILL.md")
        for action in ("draw", "witness", "illustrate", "finish", "done"):
            self.assertIn(f"`{action}`", skill)
        for prompt in set(re.findall(r"prompts/([\w-]+\.md)", skill + text_of("scripts", "ledger.py"))):
            self.assertGreater(len(text_of("prompts", prompt)), 500, prompt)
        commands = set(re.findall(r'add_parser\("([\w-]+)"', text_of("scripts", "ledger.py")))
        used = set(re.findall(r"ledger\.py ([a-z][\w-]*) RUN_DIR", skill))
        self.assertTrue(used)
        self.assertEqual(used - commands, set())
        self.assertTrue(ledger.__doc__)


if __name__ == "__main__":
    unittest.main()
