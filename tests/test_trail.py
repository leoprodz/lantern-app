import json
import subprocess
import shutil

import pytest
from lantern import explore


def test_trail_is_self_contained():
    page = explore.trail()
    assert "TRAIL_STYLES" not in page and "TRAIL_SCRIPTS" not in page
    assert "Recent reads" in page and "trailMake" in page
    assert "<script src" not in page


@pytest.mark.skipif(not shutil.which("node"), reason="requires Node.js")
def test_scene_quotes_exist_in_the_public_editions():
    script = (explore.ROOT / "trail-scenes.js").read_text()
    result = subprocess.check_output(
        ["node", "-e", script + "\nconsole.log(JSON.stringify(trailScenes))"]
    )
    scenes = json.loads(result)
    assert set(scenes) == {"coat", "dog", "bird", "ward"}
    for scene in scenes.values():
        assert len(scene["choices"]) == 2
        assert len(scene["sources"]) >= 2
        for source in scene["sources"]:
            unit = explore.passage(source["world"], source["unit"])
            assert source["quote"] in unit["text"]
