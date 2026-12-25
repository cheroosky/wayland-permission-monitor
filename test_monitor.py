import unittest

from monitor import delta, snapshot


class Monitor(unittest.TestCase):
    def data(self, n):
        return snapshot(
            lambda cmd, *args: {
                "permissions": "documents\tprivate\torg.demo\tread\tsecret\n" * n,
                "list": "org.demo\n",
                "info": "[Context]\nsockets=wayland;pulseaudio;\n[Environment]\nX=secret",
            }[cmd]
        )

    def test_privacy(self):
        data = self.data(1)
        self.assertEqual(len(data), 3)
        self.assertNotIn("secret", str(data))
        self.assertNotIn("private", str(data))

    def test_change(self):
        (change,) = delta(self.data(2), self.data(1))
        self.assertEqual((change["before"], change["after"]), (2, 1))

    def test_quiet(self):
        self.assertFalse(list(delta(self.data(1), self.data(1))))

    def test_bad_output(self):
        with self.assertRaises(ValueError):
            snapshot(lambda *args: "oops")
