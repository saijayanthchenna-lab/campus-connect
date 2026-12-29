import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from postgrest import APIError
from supabase import Client, create_client


load_dotenv()

app = Flask(__name__)

supabase_url = os.environ.get("SUPABASE_URL")
supabase_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY")
missing_settings = [
    name
    for name, value in (
        ("SUPABASE_URL", supabase_url),
        ("SUPABASE_PUBLISHABLE_KEY", supabase_key),
    )
    if not value
]
if missing_settings:
    raise RuntimeError(
        "Missing required environment variable(s): " + ", ".join(missing_settings)
    )

supabase: Client = create_client(supabase_url, supabase_key)


@app.after_request
def add_cors_headers(response):
    """Allow this public API to be called from any browser origin."""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.route("/api/<path:_path>", methods=["OPTIONS"])
def preflight(_path):
    return "", 204


def api_error(error):
    """Return database errors as JSON without exposing a Flask error page."""
    message = getattr(error, "message", str(error))
    return jsonify({"error": message}), 500


@app.route("/", methods=["GET"])
def index():
    """Health response for the backend's base URL."""
    return jsonify(
        {
            "message": "CampusConnect API is running",
            "endpoints": [
                "/api/events",
                "/api/events/<event_id>",
                "/api/registrations",
                "/api/me/registrations?user_id=<user_id>",
                "/api/events/<event_id>/registrations",
            ],
        }
    )


@app.route("/api/events", methods=["GET"])
def list_events():
    """Browse all events."""
    try:
        events = supabase.table("events").select("*").execute().data
        return jsonify(events)
    except APIError as error:
        return api_error(error)


@app.route("/api/events/<event_id>", methods=["GET"])
def get_event(event_id):
    """Return one event by its UUID."""
    try:
        event = (
            supabase.table("events")
            .select("*")
            .eq("id", event_id)
            .maybe_single()
            .execute()
            .data
        )
        if event is None:
            return jsonify({"error": "Event not found"}), 404
        return jsonify(event)
    except APIError as error:
        return api_error(error)


@app.route("/api/registrations", methods=["POST"])
def create_registration():
    """Register a supplied user for a supplied event. No login is required."""
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")
    event_id = data.get("event_id")
    if not user_id or not event_id:
        return jsonify({"error": "user_id and event_id are required"}), 400

    try:
        # The duplicate check gives the API contract's requested 409 response.
        existing = (
            supabase.table("registrations")
            .select("id")
            .eq("user_id", user_id)
            .eq("event_id", event_id)
            .maybe_single()
            .execute()
            .data
        )
        if existing is not None:
            return jsonify({"error": "User is already registered for this event"}), 409

        registration = (
            supabase.table("registrations")
            .insert({"user_id": user_id, "event_id": event_id})
            .execute()
            .data
        )
        return jsonify(registration[0]), 201
    except APIError as error:
        return api_error(error)


@app.route("/api/me/registrations", methods=["GET"])
def list_user_registrations():
    """List a user's registrations. Supply their UUID as ?user_id=<uuid>."""
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id query parameter is required"}), 400

    try:
        registrations = (
            supabase.table("registrations")
            .select("*, events(*)")
            .eq("user_id", user_id)
            .execute()
            .data
        )
        return jsonify(registrations)
    except APIError as error:
        return api_error(error)


@app.route("/api/events/<event_id>/registrations", methods=["GET"])
def list_event_registrations(event_id):
    """List every attendee for an event. Public because this application has no auth."""
    try:
        registrations = (
            supabase.table("registrations")
            .select("*, users(id, email, role)")
            .eq("event_id", event_id)
            .execute()
            .data
        )
        return jsonify(registrations)
    except APIError as error:
        return api_error(error)


if __name__ == "__main__":
    app.run()
