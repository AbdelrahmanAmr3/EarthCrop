from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from earthcrop import degree_days, season
from earthcrop.cli import main


class DegreeDays(unittest.TestCase):
    def test_daily_values(self):
        self.assertEqual(degree_days(10, 20, base=8), 7)
        self.assertEqual(degree_days(2, 6, base=8), 0)
        self.assertEqual(degree_days(4, 20, base=8), 6)  # The minimum is raised to 8.
        self.assertEqual(degree_days(20, 40, base=10, upper=30), 15)

    def test_running_total(self):
        self.assertEqual(season([(10, 20), (2, 6), (12, 24)]), [7, 7, 17])
        self.assertEqual(season([]), [])

    def test_rejects_impossible_input(self):
        for args in [(20, 10), (float("nan"), 10), (1, 2, 10, 10)]:
            with self.assertRaises(ValueError):
                degree_days(*args)


class CommandLine(unittest.TestCase):
    def run_csv(self, text):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "weather.csv"
            path.write_text(text, encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                main(["gdd", str(path)])
            return out.getvalue()

    def test_weather_file(self):
        text = self.run_csv("date,tmin_c,tmax_c\n2026-05-01,10,20\n2026-05-02,12,24\n")
        self.assertEqual(text, "date,gdd_total\n2026-05-01,7.0\n2026-05-02,17.0\n")

    def test_bad_files_stop_with_a_message(self):
        for text in ("date,tmin_c\n2026-05-01,10\n", "date,tmin_c,tmax_c\n2026-05-01,x,20\n"):
            with self.assertRaises(SystemExit):
                self.run_csv(text)


if __name__ == "__main__":
    unittest.main()
