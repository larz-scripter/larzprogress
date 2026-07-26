"""larzprogress test suite - pure stdlib unittest, zero dependencies."""

import io
import unittest

from larzprogress import ProgressBar, Spinner, progress
from larzprogress.progress import _fmt_time, _format


class FakeClock(object):
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TestFormat(unittest.TestCase):
    def test_fmt_time(self):
        self.assertEqual(_fmt_time(65), "01:05")
        self.assertEqual(_fmt_time(3661), "1:01:01")

    def test_determinate_line(self):
        line = _format(45, 100, 10.0, "Working", 20)
        self.assertIn("45%", line)
        self.assertIn("45/100", line)
        self.assertIn("it/s", line)
        self.assertIn("█", line)          # filled block
        self.assertIn("Working", line)

    def test_full_bar(self):
        line = _format(100, 100, 5.0, "", 10)
        self.assertIn("100%", line)
        self.assertNotIn("░", line)        # no empty blocks at 100%

    def test_indeterminate_line(self):
        line = _format(42, None, 10.0, "Count", 20)
        self.assertIn("42", line)
        self.assertIn("Count", line)


class TestProgressBar(unittest.TestCase):
    def test_disabled_writes_nothing(self):
        buf = io.StringIO()   # StringIO is not a tty -> auto-disabled
        bar = ProgressBar(total=10, stream=buf)
        self.assertTrue(bar.disable)
        for _ in range(10):
            bar.update()
        bar.close()
        self.assertEqual(buf.getvalue(), "")

    def test_enabled_writes(self):
        buf = io.StringIO()
        clock = FakeClock()
        bar = ProgressBar(total=4, stream=buf, disable=False, min_interval=0,
                          clock=clock)
        for i in range(4):
            clock.t = i + 1
            bar.update()
        bar.close()
        out = buf.getvalue()
        self.assertIn("4/4", out)
        self.assertIn("100%", out)
        self.assertTrue(out.endswith("\n"))

    def test_render_line(self):
        clock = FakeClock()
        clock.t = 0
        bar = ProgressBar(total=10, desc="X", disable=True, clock=clock)
        bar.current = 5
        clock.t = 2.0
        self.assertIn("50%", bar.render_line())

    def test_context_manager(self):
        buf = io.StringIO()
        with ProgressBar(total=2, stream=buf, disable=False, min_interval=0) as bar:
            bar.update(); bar.update()
        self.assertIn("2/2", buf.getvalue())


class TestProgressWrapper(unittest.TestCase):
    def test_yields_all_items(self):
        buf = io.StringIO()
        result = list(progress(range(10), stream=buf))
        self.assertEqual(result, list(range(10)))

    def test_infers_total(self):
        buf = io.StringIO()
        gen = progress([1, 2, 3], stream=buf, disable=False, min_interval=0)
        self.assertEqual(list(gen), [1, 2, 3])
        self.assertIn("3/3", buf.getvalue())

    def test_no_len_source(self):
        buf = io.StringIO()
        result = list(progress((x for x in range(5)), stream=buf))
        self.assertEqual(result, [0, 1, 2, 3, 4])


class TestSpinner(unittest.TestCase):
    def test_disabled_no_output(self):
        buf = io.StringIO()
        with Spinner("Loading", stream=buf) as sp:   # StringIO -> disabled
            self.assertTrue(sp.disable)
        self.assertEqual(buf.getvalue(), "")

    def test_enabled_runs(self):
        buf = io.StringIO()
        import time
        with Spinner("Work", stream=buf, disable=False, interval=0.01):
            time.sleep(0.05)
        # produced at least one frame, then cleared
        self.assertIn("Work", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
