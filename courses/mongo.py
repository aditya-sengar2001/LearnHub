"""Course reviews live in MongoDB. If Mongo is down, the site still works."""
import os
from datetime import datetime, timezone

try:
    from pymongo import MongoClient
    _col = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"),
                       serverSelectionTimeoutMS=1000)[os.getenv("MONGO_DB", "learnhub")]["reviews"]
except Exception:
    _col = None


def add_review(course_id, username, rating, comment):
    try:
        _col.insert_one({"course_id": course_id, "user": username, "rating": rating,
                         "comment": comment, "created": datetime.now(timezone.utc)})
        return True
    except Exception:
        return False


def get_reviews(course_id):
    try:
        return list(_col.find({"course_id": course_id}, {"_id": 0}).sort("created", -1))
    except Exception:
        return []
