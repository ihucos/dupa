"""Web browser for the taxonomy: `uv run taxonomy-serve`."""

import os

from flask import Flask, Response, abort, jsonify, request

from dupa import core

app = Flask(__name__)


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/children")
def children():
    try:
        return jsonify(core.list_children(request.args.get("path", "")))
    except ValueError:
        abort(404)


@app.get("/api/article")
def article():
    try:
        chunks = core.article(request.args.get("path", ""))
    except ValueError:
        abort(404)
    return Response(chunks, mimetype="text/markdown; charset=utf-8")


def main():
    app.run(port=int(os.environ.get("PORT", 5000)), threaded=True)


if __name__ == "__main__":
    main()
