from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import config
from extensions import limiter
from storage import store, DuplicateUserError
from utils.tokens import create_token, requires_token
from services.voice_service import MODEL_NAME, embed_from_bytes, average_embeddings, similarity

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

MIN_SAMPLES = 3


@auth_bp.route("/register", methods=["POST"])
@limiter.limit(config.RATE_LIMIT)
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not username or not email or len(password) < 6:
        return jsonify({
            "error": "Username, email and a password of at least 6 characters are required."
        }), 400

    try:
        user_id = store.create_user(username, email, generate_password_hash(password))
    except DuplicateUserError:
        return jsonify({"error": "Username or email already exists."}), 409

    return jsonify({
        "message": "User created. Voice enrollment required.",
        "user_id": user_id,
        "enroll_token": create_token(user_id, "enroll", minutes=15),
    }), 201


@auth_bp.route("/enroll-voice", methods=["POST"])
@limiter.limit(config.RATE_LIMIT)
@requires_token("enroll")
def enroll_voice(user_id):
    files = request.files.getlist("samples")
    if len(files) < MIN_SAMPLES:
        return jsonify({
            "error": f"At least {MIN_SAMPLES} voice samples are required."
        }), 400

    embeds = []
    for i, f in enumerate(files, start=1):
        try:
            embeds.append(embed_from_bytes(f.read()))
        except ValueError as e:
            return jsonify({"error": f"Sample {i}: {e}"}), 400

    voiceprint = average_embeddings(embeds)
    store.save_voiceprint(user_id, voiceprint.tolist(), len(embeds), MODEL_NAME)

    return jsonify({"message": "Voice enrolled successfully."}), 200


@auth_bp.route("/login", methods=["POST"])
@limiter.limit(config.RATE_LIMIT)
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = store.find_user_by_email(email)

    # same message for "no such user" and "wrong password",
    # so attackers can't discover which emails are registered
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401

    # Signed up but never finished recording: let them enroll now instead of locking them out.
    if store.get_voiceprint(user["id"]) is None:
        return jsonify({
            "message": "Password correct. Voice enrollment required.",
            "enroll_token": create_token(user["id"], "enroll", minutes=15),
        }), 200

    return jsonify({
        "message": "Password correct. Voice verification required.",
        "pending_token": create_token(user["id"], "pending", minutes=5),
    }), 200


@auth_bp.route("/verify-voice", methods=["POST"])
@limiter.limit(config.RATE_LIMIT)
@requires_token("pending")
def verify_voice(user_id):
    f = request.files.get("sample")
    if not f:
        return jsonify({"error": "No voice sample uploaded."}), 400

    stored = store.get_voiceprint(user_id)
    if stored is None:
        return jsonify({"error": "No voice enrolled for this account."}), 400

    try:
        embed = embed_from_bytes(f.read())
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    score = similarity(stored, embed)
    extra = {"score": round(score, 3)} if config.DEBUG_SCORES else {}

    if score < config.VOICE_THRESHOLD:
        store.log_attempt(user_id, score, False, "below threshold", request.remote_addr)
        # 403, not 401: the login token was fine, the voice was not
        return jsonify({"error": "Voice did not match.", **extra}), 403

    store.log_attempt(user_id, score, True, "", request.remote_addr)

    return jsonify({
        "message": "Login successful.",
        "session_token": create_token(user_id, "session", minutes=60),
        **extra,
    }), 200


@auth_bp.route("/me", methods=["GET"])
@requires_token("session")
def me(user_id):
    # Your own backend can call this endpoint to check who a session token belongs to.
    user = store.find_user_by_id(user_id)
    if not user:
        return jsonify({"error": "Not signed in."}), 401

    return jsonify({"id": user["id"], "username": user["username"], "email": user["email"]}), 200
