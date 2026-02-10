"""
Mini-Cloudflare Proof-of-Work Challenge System
Stateless, server-never-trusts-client architecture
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for
import hashlib
import os
from functools import wraps

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.jinja_env.cache = {}


BASE = os.getenv("BASE", "mini-cloudflare-2026")
DEFAULT_DIFFICULTY = 4

_env_difficulty = os.getenv("POW_DIFFICULTY")
if _env_difficulty is None:
    DIFFICULTY = DEFAULT_DIFFICULTY
else:
    try:
        DIFFICULTY = int(_env_difficulty)
    except ValueError:
        DIFFICULTY = DEFAULT_DIFFICULTY

DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"


def verify_hash(base, x, difficulty):
    """
    sprawdza proof of work
    serwer liczy zawsze sam
    """
    h = hashlib.sha256(f"{base}{x}".encode()).hexdigest()
    is_valid = h.startswith("0" * difficulty)
    return is_valid, h


def require_pow(view_func):
    """dekorator: wymaga poprawnego proof-of-work"""

    @wraps(view_func)
    def wrapper(*args, **kwargs):
        proof = request.args.get("proof")
        x = request.args.get("x")

        if not proof or x is None:
            return jsonify({"error": "Missing proof or x parameter"}), 403

        try:
            x_int = int(x)
        except (TypeError, ValueError):
            return jsonify({"error": "x must be an integer"}), 403

        is_valid, calculated_hash = verify_hash(BASE, x_int, DIFFICULTY)
        if not is_valid:
            return (
                jsonify(
                    {
                        "error": f"Invalid proof: hash does not start with {DIFFICULTY} zeros"
                    }
                ),
                403,
            )

        if calculated_hash != proof:
            return jsonify({"error": "Proof does not match calculated hash"}), 403

        return view_func(*args, **kwargs)

    return wrapper


def get_challenge_params():
    """parametry dla przegladarki"""
    params = {"BASE": BASE, "DIFFICULTY": DIFFICULTY, "HASH_FUNCTION": "SHA-256"}
    print(
        f"[CHALLENGE PARAMS] BASE={params['BASE']}, DIFFICULTY={params['DIFFICULTY']}"
    )
    print(f"[DEBUG] DIFFICULTY zmienna={DIFFICULTY}")
    return params


@app.before_request
def log_request():
    print(f"[REQ] {request.method} {request.path}")


@app.after_request
def add_headers(response):
    response.headers["X-Middleware"] = "on"
    return response


# endpoints


@app.route("/")
def index():
    """strona startowa"""
    return render_template("index.html", BASE=BASE, DIFFICULTY=DIFFICULTY)


@app.route("/challenge")
def challenge():
    """strona z miningiem"""
    params = get_challenge_params()
    return render_template("challenge.html", **params)


@app.route("/solve", methods=["POST"])
def solve():
    """weryfikacja proof"""
    try:
        data = request.get_json()

        # prosta walidacja
        if not data or "x" not in data:
            return jsonify({"error": "Missing x parameter", "valid": False}), 400

        try:
            x = int(data["x"])
        except (TypeError, ValueError):
            return jsonify({"error": "x must be an integer", "valid": False}), 400

        # serwer liczy sam
        is_valid, hash_hex = verify_hash(BASE, x, DIFFICULTY)

        if is_valid:
            return jsonify({"proof": hash_hex, "x": x, "valid": True}), 200
        else:
            return (
                jsonify(
                    {
                        "error": f"Hash does not start with {DIFFICULTY} zeros",
                        "valid": False,
                    }
                ),
                400,
            )

    except Exception as e:
        return jsonify({"error": f"Server error: {str(e)}", "valid": False}), 500


@app.route("/protected")
def protected():
    """chroniony zasob"""
    # pobierz parametry
    proof = request.args.get("proof")
    x = request.args.get("x")

    # walidacja
    if not proof or x is None:
        return (
            render_template(
                "protected.html", valid=False, error="Missing proof or x parameter"
            ),
            403,
        )

    try:
        x = int(x)
    except (TypeError, ValueError):
        return (
            render_template(
                "protected.html", valid=False, error="x must be an integer"
            ),
            403,
        )

    # serwer liczy sam
    is_valid, calculated_hash = verify_hash(BASE, x, DIFFICULTY)

    if not is_valid:
        return (
            render_template(
                "protected.html",
                valid=False,
                error=f"Invalid proof: hash does not start with {DIFFICULTY} zeros",
            ),
            403,
        )

    if calculated_hash != proof:
        return (
            render_template(
                "protected.html",
                valid=False,
                error="Proof does not match calculated hash",
            ),
            403,
        )

    # sukces
    return render_template(
        "protected.html", valid=True, x=x, proof=proof, difficulty=DIFFICULTY
    )


@app.route("/test")
@require_pow
def test():
    """prosty test"""
    return "hello world", 200


# error handlers


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def server_error(error):
    return jsonify({"error": "Server error"}), 500


if __name__ == "__main__":
    print("Routes:")
    for rule in app.url_map.iter_rules():
        methods = ",".join(sorted(rule.methods))
        print(f"  {methods} {rule}")

    app.run(debug=DEBUG, use_reloader=DEBUG, host="localhost", port=5000)
