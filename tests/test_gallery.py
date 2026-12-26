from unittest import TestCase
from io import BytesIO
from itertools import combinations
from gallery import create_app, OPTIONS, Local, LIMIT


class GalleryTests(TestCase):
    def setUp(self):
        self.client = create_app(Local()).test_client()

    def send(self, checks=OPTIONS, labels=(("x.txt",b"Three blue dots."),)):
        return self.client.post("/review", data=dict(show=list(checks),
            labels=[(BytesIO(raw),name) for name,raw in labels]))

    def test_all_combinations(self):
        for n in range(1,4):
            for names in combinations(OPTIONS, n):
                self.assertEqual(set(self.send(names).json["rows"][0]["measures"]),set(names))

    def test_mixed_order(self):
        r = self.send(labels=[("z.txt", b"Test."), ("n.csv",b"Bad"), ("a.txt",b"Test.")])
        rows = r.json["rows"]
        self.assertEqual([x["name"] for x in rows], ["z.txt","n.csv","a.txt"])
        self.assertIn("error", rows[1])
        self.assertEqual({rows[i]["source"] for i in (0,2)}, {"New","Cached"})

    def test_boundaries(self):
        for choices in [[],["words","mystery"]]:
            self.assertEqual(self.send(choices).status_code, 400)
        for count in [0,7]:
            self.assertEqual(self.send(labels=[("n.txt", b"x")]*count).status_code, 400)
        for text in [b"", b"\xff", b"A"*(LIMIT+1)]:
            self.assertEqual(self.send(labels=[("x.txt",text)]).status_code, 422)

    def test_manual_trigger(self):
        self.send()
        self.assertEqual(self.client.post("/edition").status_code, 403)
        self.assertEqual(self.client.post("/edition", headers={"X-Gallery":"editor"}).json["added"], 1)
        self.assertEqual(self.client.get("/summary").json["summary"]["words"], 3)

    def test_bindings(self):
        import function_app
        self.assertEqual({f.get_function_name() for f in function_app.app.get_functions()},
                         {"gallery_http","new_edition"})
