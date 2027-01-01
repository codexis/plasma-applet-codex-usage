import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
CONTENTS = ROOT / "package/contents"


class TestPackage(unittest.TestCase):
    def test_install_reinstall_remove(self):
        plugin = json.loads((ROOT / "package/metadata.json").read_text())["KPlugin"]
        self.assertEqual(plugin["Name"], "Codex Usage")
        self.assertEqual(plugin["Id"], "io.github.codexis.codexusage")
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            tool = home / "kpackagetool6"
            tool.write_text("""#!/bin/sh
set -eu
echo "$@"
if [ "$3" = --packageroot ]; then
    [ "$5" = --install ] || exit 2
    [ -z "${FAIL_INSTALL:-}" ] || exit 19
    cp -R "$6" "$4/io.github.codexis.codexusage"
fi
""")
            tool.chmod(0o755)
            # Without the stand-ins the test would restart the real shell.
            for name in ("kquitapp6", "kstart"):
                (home / name).write_text('#!/bin/sh\necho "${0##*/} $*"\n')
                (home / name).chmod(0o755)
            restart = ["kquitapp6 plasmashell", "kstart plasmashell"]
            env = {"HOME": temp, "PATH": f"{temp}:/usr/bin:/bin", "XDG_DATA_HOME": f"{temp}/data"}

            def run(*args):
                return subprocess.check_output(["bash", ROOT / "install.sh", *args], env=env, text=True).splitlines()

            install = f"--type Plasma/Applet --install {ROOT}/package"
            remove = f"--type Plasma/Applet --remove {plugin['Id']}"
            output = run()
            self.assertEqual(output[0], install)
            self.assertEqual(output[-2:], restart)

            packages = home / "data/plasma/plasmoids"
            codex = packages / plugin["Id"]
            claude = packages / "io.github.codexis.claudeusage"
            codex.mkdir(parents=True)
            claude.mkdir()
            (codex / "metadata.json").write_text("previous")
            (claude / "metadata.json").write_text("unchanged")

            env["FAIL_INSTALL"] = "1"
            with self.assertRaises(subprocess.CalledProcessError) as failure:
                run()
            self.assertEqual(failure.exception.returncode, 19)
            self.assertNotIn("plasmashell", failure.exception.output)
            self.assertEqual((codex / "metadata.json").read_text(), "previous")
            self.assertEqual(set(packages.iterdir()), {codex, claude})

            del env["FAIL_INSTALL"]
            self.assertEqual(run()[-2:], restart)
            self.assertEqual(json.loads((codex / "metadata.json").read_text())["KPlugin"], plugin)
            self.assertEqual(set(packages.iterdir()), {codex, claude})
            self.assertEqual(run("--remove"), [remove])
            self.assertEqual((claude / "metadata.json").read_text(), "unchanged")

    def test_settings_bindings(self):
        schema = ET.parse(CONTENTS / "config/main.xml")
        keys = {entry.attrib["name"] for entry in schema.findall(".//{*}entry")}
        pages = (CONTENTS / "config/config.qml").read_text()
        settings = "".join((CONTENTS / "ui" / file).read_text()
                           for file in re.findall(r'source: "(.*?\.qml)"', pages))
        self.assertEqual(set(re.findall(r"property\s+\w+\s+cfg_(\w+)", settings)), keys)
        widget = "".join((CONTENTS / "ui" / file).read_text() for file in ("main.qml", "ThemeAdapter.qml"))
        self.assertEqual(set(re.findall(r"plasmoid\.configuration\.(\w+)", widget)), keys)
