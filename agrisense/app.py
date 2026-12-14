from flask import Flask, jsonify, request

import config
import db
from blueprints.main import main_bp
from blueprints.api import api_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(config)
    db.init()

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(Exception)
    def handle_error(e):
        if request.path.startswith("/api/"):
            code = getattr(e, "code", 500)
            
            return jsonify({"error": str(e)}), code
        raise e

    return app


app = create_app()

if __name__ == "__main__":
    print(f"Data backend: {db.backend_name()}")
    app.run(host="127.0.0.1", port=5000, debug=config.DEBUG)
