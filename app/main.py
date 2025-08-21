import os
from flask import Flask, render_template, send_from_directory
from .api import bp as api_bp


def create_app() -> Flask:
    app = Flask(__name__, static_folder=os.path.join("static"), template_folder=os.path.join("templates"))
    app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key-change-me")

    # Register API
    app.register_blueprint(api_bp)

    @app.get("/healthz")
    def healthcheck():
        return {"status": "ok"}

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/s/<share_id>")
    def shared(share_id: str):
        storage_shared = os.path.join(app.root_path, "storage", "shared")
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            fname = f"{share_id}{ext}"
            path = os.path.join(storage_shared, fname)
            if os.path.exists(path):
                return send_from_directory(storage_shared, fname, as_attachment=False)
        return {"error": "Not found"}, 404

    @app.get("/files/<path:relpath>")
    def files(relpath: str):
        safe_rel = os.path.normpath(relpath)
        if safe_rel.startswith(".."):
            return {"error": "Invalid path"}, 400
        abs_path = os.path.join(app.root_path, safe_rel)
        directory = os.path.dirname(abs_path)
        filename = os.path.basename(abs_path)
        if not os.path.exists(abs_path):
            return {"error": "Not found"}, 404
        return send_from_directory(directory, filename, as_attachment=False)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)

