import json
import unittest
import panel_geometry as p

PROFILE = json.loads(p.PROFILE.read_text())


def project(**kwargs):
    args = dict(board="xiaomi,rodin", output="internal", panel=(1220, 2712),
                logical=(390, 867), clockwise=0)
    args.update(kwargs)
    return p.project(PROFILE, **args)


class PanelGeometry(unittest.TestCase):
    def test_reported_physical_sizes(self):
        for viewport, expected in [
            ((1220, 2712), [571, 0, 649, 102]),
            ((488, 1084), [228, 0, 260, 41]),
            ((406, 904), [190, 0, 216, 34]),
            ((390, 867), [182, 0, 208, 33]),
        ]:
            with self.subTest(viewport=viewport):
                self.assertEqual(project(logical=viewport)["rect_logical"], expected)

    def test_rotations_cover_all_edges(self):
        for angle, viewport, expected in [
            (90, (867,390), [834,182,867,208]),
            (180, (390,867), [182,834,208,867]),
            (270, (867,390), [0,182,33,208]),
        ]:
            with self.subTest(angle=angle):
                self.assertEqual(project(clockwise=angle, logical=viewport)["rect_logical"], expected)

    def test_fullscreen_nesting_does_not_apply_parent_scale_twice(self):
        self.assertEqual(project(output="internal-nested-fullscreen"), project())

    def test_never_impose_physical_hole_on_other_outputs(self):
        for output in p.OTHER:
            self.assertEqual(project(output=output),
                             {"state": "not_applicable", "rect_logical": None})

    def test_do_not_guess_identity_crop_or_transform(self):
        for kw in ({"board":"other"}, {"output":"unknown"}, {"output":"other"}, {"panel":(1080,2400)},
                   {"logical":(540,960)}, {"logical":(0,0)}, {"clockwise":45},
                   {"clockwise":True}, {"logical":(390,True)}):
            with self.subTest(kw=kw):
                self.assertEqual(project(**kw), {"state":"unknown","rect_logical":None})


if __name__ == "__main__":
    unittest.main()
