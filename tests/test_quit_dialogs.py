"""U1: the two exit dialogs are alternatives, with exact-button rules mirrored in Python."""
import unittest


def action(text):
    low = text.lower()
    if "save and quit" in low:
        return "No"
    if "quit game and exit?" in low or "quit your current game and exit" in low or "are you sure you want to exit" in low:
        return "Yes"
    return None


SAVE = "Save before quitting? Do you want to save and quit?"
CONFIRM = "Quit Game And Exit? Are you sure you want to quit your current game and exit Football Manager?"


class QuitDialogs(unittest.TestCase):
    def test_save_alone_clicks_no(self):
        self.assertEqual(action(SAVE), "No")

    def test_confirm_alone_clicks_yes(self):
        self.assertEqual(action(CONFIRM), "Yes")

    def test_save_then_confirm(self):
        self.assertEqual([action(SAVE), action(CONFIRM)], ["No", "Yes"])

    def test_unknown_falls_through(self):
        self.assertIsNone(action("Some other dialog"))


if __name__ == "__main__":
    unittest.main()
