"""Batch review and gallery catalogue routes."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter
import os
from flask import Flask, jsonify, request, render_template
from werkzeug.utils import secure_filename
from catalogue import Collection, Local, examine
from editions import overview, publish

OPTIONS = ("words", "openings", "lengths")
LIMIT = 512 * 1024
POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="label")


def configured_store():
    if "GLAZE_STORAGE" in os.environ:
        return Collection(os.environ["GLAZE_STORAGE"], os.environ["GLAZE_ID"])
    return Local()


def create_app(store):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=6*LIMIT+64000, MAX_FORM_PARTS=16)
    app.json.sort_keys = False

    @app.after_request
    def headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        return response

    @app.errorhandler(413)
    def too_big(_):
        return jsonify(error="The upload exceeds the gallery limit."), 413

    @app.get("/")
    @app.get("/collection")
    def home():
        return render_template("gallery.html", collection=request.path=="/collection")

    @app.get("/health")
    def health():
        return dict(engine=type(store).__name__, version=os.getenv("GLAZE_VERSION","local"))

    @app.get("/sample")
    def sample():
        return jsonify({p.name:p.read_text(encoding="utf8") for p in
                        sorted((Path(app.root_path)/"labels").glob("*.txt"))})

    @app.post("/review")
    def review():
        start = perf_counter()
        chosen = set(request.form.getlist("show"))
        if not chosen or chosen.difference(OPTIONS):
            return jsonify(error="Choose at least one recognised measure."), 400
        entries = request.files.getlist("labels")
        if not 1 <= len(entries) <= 6:
            return jsonify(error="Choose between one and six labels."), 400
        work = [(secure_filename(f.filename or "")[:100], f.stream.read(LIMIT+1))
                for f in entries]

        def check(item):
            name, raw = item
            t = perf_counter()
            if not name.lower().endswith(".txt") or len(raw)>LIMIT:
                return dict(name=name, error="Expected a .txt file up to 512 KiB.")
            try:
                digest, source, result = examine(store, name, raw)
            except ValueError:
                return dict(name=name, error="Check the text, UTF-8 encoding and word lengths.")
            except TimeoutError:
                return dict(name=name, error="This label is busy. Try again.")
            return dict(name=name, digest=digest, source=source, total=result["total"],
                        sentences=result["sentences"], questions=result["questions"],
                        measures={k:result[k] for k in OPTIONS if k in chosen},
                        ms=round(1000*(perf_counter()-t), 2))

        rows = list(POOL.map(check, work))
        status = 422 if all("error" in row for row in rows) else 200
        return jsonify(rows=rows, elapsed=round(1000*(perf_counter()-start), 2)), status

    @app.get("/summary")
    def summary():
        return jsonify(overview(store))

    @app.post("/edition")
    def edition():
        if request.headers.get("X-Gallery") != "editor":
            return jsonify(error="Use the collection page."), 403
        try:
            return jsonify(added=publish(store, "Manual"))
        except TimeoutError:
            return jsonify(error="Publication in progress. Try again."), 429

    return app


if __name__ == "__main__":
    from threading import Event, Thread
    local = Local()

    def clock():
        while not Event().wait(max(15, int(os.getenv("GLAZE_SECONDS", "28800")))):
            publish(local, "Local timer")

    Thread(target=clock, daemon=True).start()
    create_app(local).run(port=5091, threaded=True)
