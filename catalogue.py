"""Content-addressed labels. The first complete row is immutable."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from threading import Lock
import json
import time
import zlib
from reading import profile


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Local:
    def __init__(self):
        self.items = {}
        self.locks = [Lock() for _ in range(256)]
        self.snapshot = None

    def hold(self, key):
        return self.locks[int(key[:2], 16)]

    def find(self, key):
        return self.items.get(key)

    def insert(self, key, row):
        self.items.setdefault(key, row)

    def keys(self):
        return list(self.items)

    def load(self):
        return self.snapshot

    def save(self, content):
        self.snapshot = content


class Collection:
    def __init__(self, account, identity):
        from azure.data.tables import TableClient
        from azure.identity import ManagedIdentityCredential
        from azure.storage.blob import ContainerClient
        credential = ManagedIdentityCredential(client_id=identity)
        self.table = TableClient(f"https://{account}.table.core.windows.net",
                                 "LabelIndex", credential=credential)
        self.container = ContainerClient(f"https://{account}.blob.core.windows.net",
                                         "gallery", credential=credential)

    @contextmanager
    def hold(self, key):
        from azure.core.exceptions import HttpResponseError, ResourceExistsError
        blob = self.container.get_blob_client("locks/" + key)
        try:
            blob.upload_blob(b"", overwrite=False)
        except ResourceExistsError:
            pass
        deadline = time.monotonic() + 12
        while True:
            try:
                lease = blob.acquire_lease(lease_duration=60)
                break
            except HttpResponseError as exc:
                if exc.status_code != 409:
                    raise
                if time.monotonic() > deadline:
                    raise TimeoutError("The gallery is busy. Retry shortly.") from exc
                time.sleep(.12)
        try:
            yield
        finally:
            lease.release()

    def find(self, key):
        from azure.core.exceptions import ResourceNotFoundError
        try:
            return self.table.get_entity(partition_key=key[:2], row_key=key)
        except ResourceNotFoundError:
            return None

    def insert(self, key, row):
        from azure.core.exceptions import ResourceExistsError
        try:
            self.table.create_entity(dict(PartitionKey=key[:2], RowKey=key, **row))
        except ResourceExistsError:
            pass

    def keys(self):
        return [r["RowKey"] for r in self.table.list_entities(select=["RowKey"])]

    def load(self):
        from azure.core.exceptions import ResourceNotFoundError
        try:
            return self.container.download_blob("edition.db").readall()
        except ResourceNotFoundError:
            return None

    def save(self, content):
        self.container.upload_blob("edition.db", content, overwrite=True)


def decode(row):
    return json.loads(zlib.decompress(row["Analysis"]))


def examine(store, label, raw):
    key = sha256(raw).hexdigest()
    found = store.find(key)
    if found is not None:
        return key, "Cached", decode(found)
    with store.hold(key):
        found = store.find(key)
        if found is not None:
            return key, "Cached", decode(found)
        result = profile(raw)
        packed = zlib.compress(json.dumps(result, ensure_ascii=False).encode())
        if len(packed) > 60000:
            raise ValueError("The profile exceeds the row limit.")
        store.insert(key, dict(Analysis=packed, Original=label,
                               Added=now(), Bytes=len(raw)))
        return key, "New", result
