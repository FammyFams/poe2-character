import unittest
from unittest.mock import patch

import organize


class FakeGame:
    def __init__(self, frames):
        self.frames = list(frames)

    def panel(self, tab=None):
        return self.frames.pop(0) if len(self.frames) > 1 else self.frames[0]


class LateDraw(unittest.TestCase):
    """A frame here is the set of filled slots."""

    def setUp(self):
        for target, value in (('occupied', lambda frame, p: p in frame), ('header', lambda frame: 0)):
            patcher = patch.object(organize, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(organize.time, 'sleep')
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_waits_for_a_late_pickup(self):
        organize.verify_board({5, 7}, 0, {7: 'x'}, FakeGame([{5, 7}, {7}]))

    def test_still_stops_when_the_slot_stays_wrong(self):
        with self.assertRaises(BaseException):
            organize.verify_board({5, 7}, 0, {7: 'x'}, FakeGame([{5, 7}]))

    def test_does_not_wait_without_a_game(self):
        with self.assertRaises(BaseException):
            organize.verify_board({5, 7}, 0, {7: 'x'})


if __name__ == '__main__':
    unittest.main()
