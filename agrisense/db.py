"""
Thin data layer. Tries MongoDB Atlas first (config.MONGO_URI); if that's
empty or unreachable, silently falls back to a local JSON file so the app
runs with zero setup on any machine.
"""

import os
import json
import time
import uuid

import config

LOCAL_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "local_history.json")

_client = None
_collection = None
_mongo_ok = False


def _try_connect_mongo():
    global _client, _collection, _mongo_ok
    if not config.MONGO_URI:
        return False
    try:
        from pymongo import MongoClient
        _client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=2500)
        _client.admin.command("ping")
        _collection = _client["agrisense"]["history"]
        _mongo_ok = True
        return True
    except Exception as e:
        print(f"[db] MongoDB unavailable ({e}); falling back to local JSON store.")
        _mongo_ok = False
        return False


def _load_local():
    if not os.path.exists(LOCAL_DB_PATH):
        return []
    try:
        with open(LOCAL_DB_PATH, "r") as f:
            return json.load(f)
    except Exception:
        return []


def _save_local(records):
    os.makedirs(os.path.dirname(LOCAL_DB_PATH), exist_ok=True)
    with open(LOCAL_DB_PATH, "w") as f:
        json.dump(records, f, indent=2)


def init():
    _try_connect_mongo()


def insert_record(record: dict) -> dict:
    record = dict(record)
    record.setdefault("_id", str(uuid.uuid4()))
    record.setdefault("created_at", time.time())

    if _mongo_ok:
        try:
            _collection.insert_one(dict(record))
            return record
        except Exception as e:
            print(f"[db] Mongo insert failed ({e}); writing to local fallback instead.")

    records = _load_local()
    records.append(record)
    _save_local(records)
    return record


def get_history(limit: int = 50) -> list:
    if _mongo_ok:
        try:
            docs = list(_collection.find().sort("created_at", -1).limit(limit))
            for d in docs:
                d["_id"] = str(d["_id"])
            return docs
        except Exception as e:
            print(f"[db] Mongo read failed ({e}); reading local fallback instead.")

    records = _load_local()
    records.sort(key=lambda r: r.get("created_at", 0), reverse=True)
    return records[:limit]


def total_co2_saved() -> float:
    records = get_history(limit=10_000)
    return round(sum(r.get("greener_alternative", {}).get("co2e_saved_kg", 0) or 0 for r in records), 2)


def backend_name() -> str:
    return "MongoDB Atlas" if _mongo_ok else "Local JSON fallback"
