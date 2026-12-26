from unittest import TestCase
from infra.release import placeholder, build
from pathlib import Path
import hashlib
from io import BytesIO
from zipfile import ZipFile


class ReleaseTest(TestCase):
    def test_linux_archive(self):
        version = hashlib.sha256(hashlib.sha256(Path("host.json").read_bytes()).hexdigest().encode()).hexdigest()
        data = BytesIO()
        build(dict(files=["host.json"], version=version), data)
        with ZipFile(data) as z:
            self.assertEqual(z.getinfo("host.json").external_attr >> 16, 0o100644)
        with self.assertRaises(ValueError):
            build(dict(files=["host.json"],version="changed"),BytesIO())

    def test_configuration(self):
        blank = "DefaultEndpointsProtocol=https;AccountName=demo;AccountKey=;EndpointSuffix=core.windows.net"
        self.assertTrue(placeholder(blank, "demo"))
        self.assertFalse(placeholder(blank, "wrong"))
        self.assertFalse(placeholder(blank.replace("Key=;", "Key=example;"),"demo"))
