"""Progress bars and spinners that behave in a pipe.

Wrap a loop and get a live progress bar with percentage, counts, rate, and ETA -
or a spinner for work of unknown length. The part most home-grown progress code
gets wrong: when output isn't a terminal (a log file, a CI pipe), larzprogress
**stays silent** instead of spraying carriage returns and bar characters into your
logs. Pure standard library.

    from larzprogress import progress, ProgressBar, Spinner

    for item in progress(items, desc="Processing"):
        handle(item)

    with Spinner("Connecting"):
        connect()
"""

import sys
import threading
import time


def _fmt_time(seconds):
    seconds = int(seconds)
    m, s = divmod(seconds, 60)
    if m >= 60:
        h, m = divmod(m, 60)
        return "%d:%02d:%02d" % (h, m, s)
    return "%02d:%02d" % (m, s)


def _format(current, total, elapsed, desc, width):
    prefix = (desc + ": ") if desc else ""
    rate = current / elapsed if elapsed > 0 else 0.0
    if total:
        frac = min(1.0, current / total) if total else 0.0
        filled = int(frac * width)
        bar = "█" * filled + "░" * (width - filled)
        eta = (total - current) / rate if rate > 0 else 0
        return ("%s%3d%%|%s| %d/%d [%s<%s, %.1f it/s]"
                % (prefix, int(frac * 100), bar, current, total,
                   _fmt_time(elapsed), _fmt_time(eta), rate))
    return "%s%d [%s, %.1f it/s]" % (prefix, current, _fmt_time(elapsed), rate)


class ProgressBar(object):
    """A progress bar. Call :meth:`update` as work completes. Silent on non-TTY
    output unless you force ``disable=False``."""

    def __init__(self, total=None, desc="", width=30, stream=None, disable=None,
                 min_interval=0.05, clock=None):
        self.total = total
        self.desc = desc
        self.width = width
        self.stream = stream or sys.stderr
        self.disable = (not self._isatty()) if disable is None else disable
        self.min_interval = min_interval
        self.clock = clock or time.time
        self.current = 0
        self.start = self.clock()
        self._last = 0.0
        self._closed = False

    def _isatty(self):
        try:
            return bool(self.stream.isatty())
        except Exception:
            return False

    def render_line(self):
        return _format(self.current, self.total, self.clock() - self.start,
                       self.desc, self.width)

    def update(self, n=1):
        self.current += n
        if self.disable:
            return
        now = self.clock()
        if now - self._last >= self.min_interval:
            self._last = now
            self._write()

    def set_total(self, total):
        self.total = total

    def _write(self):
        self.stream.write("\r" + self.render_line())
        self.stream.flush()

    def close(self):
        if self._closed:
            return
        self._closed = True
        if not self.disable:
            self._write()
            self.stream.write("\n")
            self.stream.flush()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


def progress(iterable, total=None, desc="", **kwargs):
    """Wrap ``iterable`` with a progress bar, yielding its items."""
    if total is None:
        try:
            total = len(iterable)
        except TypeError:
            total = None
    bar = ProgressBar(total=total, desc=desc, **kwargs)
    try:
        for item in iterable:
            yield item
            bar.update(1)
    finally:
        bar.close()


class Spinner(object):
    """An indeterminate spinner for tasks of unknown length. Use as a context
    manager; silent on non-TTY output."""

    FRAMES = "|/-\\"

    def __init__(self, desc="", stream=None, disable=None, interval=0.1):
        self.desc = desc
        self.stream = stream or sys.stderr
        self.disable = (not self._isatty()) if disable is None else disable
        self.interval = interval
        self._stop = threading.Event()
        self._thread = None

    def _isatty(self):
        try:
            return bool(self.stream.isatty())
        except Exception:
            return False

    def _spin(self):
        i = 0
        while not self._stop.is_set():
            frame = self.FRAMES[i % len(self.FRAMES)]
            self.stream.write("\r%s %s" % (frame, self.desc))
            self.stream.flush()
            i += 1
            self._stop.wait(self.interval)

    def __enter__(self):
        if not self.disable:
            self._thread = threading.Thread(target=self._spin, daemon=True)
            self._thread.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=1)
            self.stream.write("\r" + " " * (len(self.desc) + 4) + "\r")
            self.stream.flush()
        return False
