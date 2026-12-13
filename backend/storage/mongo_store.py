from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from storage.base import DuplicateUserError, Store, now


class MongoStore(Store):
    def __init__(self, url):
        self.client = MongoClient(url, serverSelectionTimeoutMS=5000)
        # Use the database named in the URL, or "voice_auth" if there is none.
        self.db = self.client.get_default_database(default="voice_auth")
        self.users = self.db["users"]
        self.voiceprints = self.db["voiceprints"]
        self.auth_logs = self.db["auth_logs"]
        self.settings = self.db["settings"]

    def init(self):
        self.client.admin.command("ping")
        self.users.create_index("email", unique=True)
        self.users.create_index("username", unique=True)
        self.voiceprints.create_index("user_id", unique=True)
        self.auth_logs.create_index([("user_id", 1), ("timestamp", -1)])

    def _user(self, doc):
        if not doc:
            return None
        return {
            "id": str(doc["_id"]),
            "username": doc["username"],
            "email": doc["email"],
            "password_hash": doc["password_hash"],
        }

    def create_user(self, username, email, password_hash):
        try:
            result = self.users.insert_one({
                "username": username,
                "email": email,
                "password_hash": password_hash,
                "created_at": now(),
            })
        except DuplicateKeyError:
            raise DuplicateUserError()
        return str(result.inserted_id)

    def find_user_by_email(self, email):
        return self._user(self.users.find_one({"email": email}))

    def find_user_by_id(self, user_id):
        try:
            return self._user(self.users.find_one({"_id": ObjectId(user_id)}))
        except InvalidId:
            return None

    def save_voiceprint(self, user_id, embedding, sample_count, model):
        oid = ObjectId(user_id)
        self.voiceprints.update_one(
            {"user_id": oid},
            {"$set": {"user_id": oid, "embedding": embedding, "sample_count": sample_count,
                      "model": model, "updated_at": now()}},
            upsert=True,
        )

    def get_voiceprint(self, user_id):
        doc = self.voiceprints.find_one({"user_id": ObjectId(user_id)})
        return doc["embedding"] if doc else None

    def log_attempt(self, user_id, score, success, reason, ip):
        self.auth_logs.insert_one({
            "user_id": ObjectId(user_id), "score": score, "success": success,
            "reason": reason, "ip": ip, "timestamp": now(),
        })

    def get_or_create_setting(self, key, make_value):
        # $setOnInsert only writes when the document is new, so two servers
        # starting at once still end up with the same value.
        self.settings.update_one({"_id": key}, {"$setOnInsert": {"value": make_value()}}, upsert=True)
        return self.settings.find_one({"_id": key})["value"]
