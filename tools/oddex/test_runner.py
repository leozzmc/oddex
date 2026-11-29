"""The headless runner's reset watch (tools/headless/runner.c): needs the built runner and ROM, so it is
skipped on a tree that has neither."""
import os, subprocess, tempfile, unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RUN = os.environ.get("ODDEX_RUN", os.path.expanduser("~/oddex-toolchain/bin/oddex-run"))
ROM, ELF = (os.path.join(ROOT, "game", "pokeemerald." + e) for e in ("gba", "elf"))
NM = os.path.expanduser("~/oddex-toolchain/arm-none-eabi/bin/arm-none-eabi-nm")


@unittest.skipUnless(all(os.path.exists(p) for p in (RUN, ROM, ELF, NM)), "runner, ROM or nm missing")
class ResetWatchTest(unittest.TestCase):
    def run_script(self, text):
        gmain = next(int(l.split()[0], 16) for l in subprocess.run([NM, ELF], capture_output=True, text=True).stdout.splitlines()
                     if l.endswith(" gMain"))
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "s.txt"), "w") as f:
                f.write(text)
            env = dict(os.environ, ODDEX_RESET_WATCH=hex(gmain + 0x20))   # gMain.vblankCounter1, as check_oddex.sh
            return subprocess.run([RUN, ROM, os.path.join(d, "s.txt")], capture_output=True, text=True, env=env, cwd=d).stderr

    RESET = "wait 600\n{}hold A+B+START+SELECT 10\nwait 120\n"   # the game's own soft-reset keys

    def test_a_reset_is_reported(self):
        self.assertIn("ODDEX_RESET game reset", self.run_script(self.RESET.format("")))

    def test_an_expected_reset_is_not(self):
        err = self.run_script(self.RESET.format("expect-reset\n"))
        self.assertNotIn("ODDEX_RESET", err)
        self.assertIn("as the script expected", err)

    def test_an_expected_reset_that_never_comes_is_reported(self):
        self.assertIn("ODDEX_RESET the script expected a reset that never came", self.run_script("expect-reset\nwait 100\n"))


if __name__ == "__main__":
    unittest.main()
