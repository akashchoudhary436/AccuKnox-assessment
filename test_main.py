import sys
import unittest
from unittest.mock import MagicMock

# Mocks
class Signal:
    def __init__(self):
        self.receivers = []

    def connect(self, receiver, sender=None, **kwargs):
        self.receivers.append((receiver, sender))

    def send(self, sender, instance, **kwargs):
        for receiver, connected_sender in self.receivers:
            if connected_sender is sender:
                receiver(sender=sender, instance=instance, **kwargs)

    def disconnect(self, receiver, sender=None, **kwargs):
        # Implement disconnect if needed
        self.receivers = [r for r in self.receivers if r[0] != receiver]

post_save = Signal()

def receiver(signal, sender, **kwargs):
    def decorator(func):
        signal.connect(func, sender=sender)
        return func
    return decorator

class MockUser:
    objects = MagicMock()
    def __init__(self, username=""):
        self.username = username
        self.first_name = ""
        self.pk = 1

    def save(self, *args, **kwargs):
        # Simulate DB save
        post_save.send(sender=MockUser, instance=self)

User = MockUser
transaction = MagicMock()
time_module = MagicMock()

class TestSignalRecursion(unittest.TestCase):
    def setUp(self):
        # Clear previous handlers to avoid side effects
        post_save.receivers = []

        # Reload main.py logic
        # Since we cannot easily unimport or reload just the function,
        # we will exec the file again. This registers handlers again.
        with open("main.py", "r") as f:
            code = f.read()

        g = {
            'User': User,
            'post_save': post_save,
            'receiver': receiver,
            'transaction': transaction,
            'time': time_module,
            'print': lambda *args: None # suppress print
        }
        exec(code, g)

    def test_save_does_not_recurse_infinitely(self):
        sys.setrecursionlimit(200) # Enough for a few calls, but fail if infinite
        user = User(username="test_user")
        try:
            user.save()
        except RecursionError:
            self.fail("RecursionError raised during save()")

        self.assertEqual(user.first_name, "John")

if __name__ == "__main__":
    unittest.main()
