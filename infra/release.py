"""Package a reviewed file list, then verify the HTTP and reporting routes."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from urllib.request import urlopen
import zipfile


def build(plan, target):
    root = Path(__file__).resolve().parents[1]
    digest = hashlib.sha256()
    with zipfile.ZipFile(target, "w") as archive:
        for filename in plan["files"]:
            source = (root / filename).resolve()
            if root not in source.parents or source.suffix not in {
                    ".py",".json",".txt",".css",".svg",".js",".html",".sql"}:
                raise ValueError("Unexpected package member")
            contents = source.read_bytes()
            digest.update(hashlib.sha256(contents).hexdigest().encode())
            item = zipfile.ZipInfo(filename)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, contents, compress_type=zipfile.ZIP_DEFLATED)
    if digest.hexdigest() != plan["version"]:
        raise ValueError("Package changed after terraform plan")


def placeholder(value, account):
    if not value:
        return True
    fields = [s for s in value.split(";") if s]
    return len(fields)==4 and set(fields)=={
        "AccountName="+account, "AccountKey=", "DefaultEndpointsProtocol=https",
        "EndpointSuffix=core.windows.net"}


def release(plan):
    def azure(*command, silent=False):
        p = subprocess.run([shutil.which("az"), *command, "--subscription",
                            plan["subscription"], "--only-show-errors",
                            "-o", "none" if silent else "json"], capture_output=True)
        if p.returncode:
            raise RuntimeError("Command failed at " + " ".join(command[:3]))
        if p.stdout.strip():
            return json.loads(p.stdout)

    who = azure("account","show")
    if who["id"]!=plan["subscription"] or who["tenantId"]!=plan["tenant"]:
        raise RuntimeError("Azure scope mismatch")
    target = ("-n", plan["app"], "-g", plan["group"])
    settings = ("functionapp","config","appsettings")
    cleanup = []
    for row in azure(*settings,"list",*target):
        if row["name"] in {"AzureWebJobsStorage","DEPLOYMENT_STORAGE_CONNECTION_STRING"}:
            if not placeholder(row.get("value"), plan["account"]):
                raise RuntimeError("Unexpected storage configuration. Check privately.")
            cleanup.append(row["name"])
    if cleanup:
        azure(*settings,"delete",*target,"--setting-names",*cleanup,silent=True)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/"gallery.zip"
        build(plan, path)
        azure("functionapp","deployment","source","config-zip",*target,
              "--build-remote","true","--src",str(path),"--timeout","600",silent=True)

    base = "https://" + plan["app"] + ".azurewebsites.net"
    for _ in range(40):
        try:
            with urlopen(base+"/health", timeout=15) as reply:
                status = json.load(reply)
            if status == dict(engine="Collection", version=plan["version"]):
                with urlopen(base+"/summary", timeout=20) as reply:
                    if "summary" in json.load(reply):
                        print("Verified catalogue and report", plan["version"])
                        return
        except (ValueError,OSError):
            pass
        time.sleep(4)
    raise RuntimeError("Check the host and data access before using the service")


if __name__ == "__main__":
    release(json.loads(os.environ["DELIVERY"]))
