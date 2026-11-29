class AutoLock:
    """Locks the vault after a period without any mouse or keyboard activity.

    It only needs a Tk window with `after` / `after_cancel`, so it can be tested with a fake one.
    """

    def __init__(self, root, minutes, on_lock):
        self.root = root
        self.delay_ms = int(minutes * 60 * 1000)
        self.on_lock = on_lock
        self.active = False
        self._timer = None

    @property
    def enabled(self):
        return self.delay_ms > 0

    def start(self):
        """Call this when the user logs in."""
        self.active = True
        self.reset()

    def stop(self):
        """Call this when the user logs out."""
        self.active = False
        self._cancel()

    def reset(self, event=None):
        """Call this on every key press or mouse move: it restarts the countdown."""
        if not (self.active and self.enabled):
            return
        self._cancel()
        self._timer = self.root.after(self.delay_ms, self._expire)

    def _cancel(self):
        if self._timer is not None:
            self.root.after_cancel(self._timer)
            self._timer = None

    def _expire(self):
        self._timer = None
        if self.active:
            self.active = False
            self.on_lock()
