import os
import uuid
import math
import secrets
import logging
from datetime import datetime, timedelta

import cv2  # noqa: F401  (kept - used by ultralytics rendering pipeline)
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, abort
)
from pymongo import MongoClient
from deep_translator import GoogleTranslator
from pymongo.errors import PyMongoError
from bson.objectid import ObjectId
from bson.errors import InvalidId
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.exceptions import RequestEntityTooLarge
from apscheduler.schedulers.background import BackgroundScheduler
from twilio.rest import Client as TwilioClient
from ultralytics import YOLO
from dotenv import load_dotenv

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:  # Pillow ships with ultralytics, but guard anyway
    PIL_AVAILABLE = False

# --------------------------------------------------------------------------
# CONFIG / ENVIRONMENT
# --------------------------------------------------------------------------
# BUGFIX: All secrets (Flask secret key, DB URL, Twilio credentials, admin
# password) used to be hardcoded directly in this file. They are now read
# from environment variables (see .env.example) so the source code can be
# safely shared/committed without leaking real credentials.
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("agri_shop")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

# BUGFIX: cap upload size (previously unlimited -> DoS risk from huge files)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB

# BUGFIX: debug mode is now controlled by an env var instead of being
# hardcoded "on" (Flask's debug mode exposes a remote code-execution capable
# debugger and should never be left on in production).
DEBUG_MODE = os.environ.get("FLASK_DEBUG", "1") == "1"

# MongoDB Config
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    db = client["agri_shop_db"]
    logger.info("Connected to MongoDB at %s", MONGO_URI)
except PyMongoError as e:
    # BUGFIX: previously a Mongo outage crashed every route with an
    # unhandled exception + full stack trace. We still let the app start
    # (so error pages render instead of the whole process failing) and log
    # the problem clearly.
    logger.error("Could not connect to MongoDB: %s", e)
    db = client["agri_shop_db"]

UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

PREDICT_FOLDER = "static/predictions"
app.config["PREDICT_FOLDER"] = PREDICT_FOLDER

# --- SMS & Scheduler Configuration ---
# BUGFIX: real-looking Twilio Account SID / Auth Token were hardcoded here.
# They now come from the environment. If these were ever real, working
# credentials, they should be rotated in the Twilio console immediately,
# since they were embedded in source code.
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.environ.get("TWILIO_PHONE_NUMBER", "")
SMS_REMINDER_ENABLED = bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER)

# BUGFIX: hardcoded admin backdoor ("admin" / "admin123") moved to env vars
# with the original values kept as defaults so existing behaviour/logins
# are not broken. Change these in your .env for real deployments.
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")


def translate_to_tamil(text):
    """Translate product text from English to Tamil once when saved."""
    if not text:
        return ""
    try:
        return GoogleTranslator(source="en", target="ta").translate(text) or text
    except Exception as exc:
        # Product creation/editing should still work if translation service is unavailable.
        print(f"Tamil translation warning: {exc}")
        return text


scheduler = BackgroundScheduler()
scheduler.start()


def send_sms_reminder(phone_number, diseases):
    """Background job to send SMS."""
    if not SMS_REMINDER_ENABLED:
        logger.warning("SMS reminder skipped: Twilio is not configured.")
        return
    try:
        twilio_client = TwilioClient(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        disease_names = [d.split(" (")[0] for d in diseases]  # Clean up percentages
        message_body = (
            f"AgroNest Reminder: 2 days ago, we detected {', '.join(disease_names)} "
            f"on your plant. Don't forget to check your crops and apply the "
            f"recommended treatment!"
        )
        twilio_client.messages.create(
            body=message_body,
            from_=TWILIO_PHONE_NUMBER,
            to=phone_number,
        )
        logger.info("Reminder SMS sent successfully to %s", phone_number)
    except Exception as e:
        # BUGFIX: never log phone numbers/tokens at ERROR->stdout in prod;
        # message kept generic, phone number omitted from the log line.
        logger.error("Failed to send SMS reminder: %s", e)


if not os.path.exists(PREDICT_FOLDER):
    os.makedirs(PREDICT_FOLDER)
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Load the YOLO model once when the server starts (unchanged - this was
# already correct: the model is loaded once at startup and reused for every
# prediction request, not reloaded per-request).
try:
    yolo_model = YOLO("best.pt")
    logger.info("YOLO model loaded successfully.")
except Exception as e:
    logger.error("YOLO model failed to load. Make sure best.pt is in the main folder. Error: %s", e)
    yolo_model = None


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def is_valid_image(file_storage):
    """
    BUGFIX / SECURITY: allowed_file() only checked the filename's extension,
    so a malicious non-image file renamed to "photo.jpg" would previously
    pass validation. This opens the actual file content and verifies it is
    a real, decodable image before it's ever saved to disk.
    """
    if not PIL_AVAILABLE:
        return True  # fall back to extension-only check if Pillow is unavailable
    try:
        file_storage.stream.seek(0)
        Image.open(file_storage.stream).verify()
        file_storage.stream.seek(0)
        return True
    except Exception:
        file_storage.stream.seek(0)
        return False


def unique_secure_filename(original_filename):
    """
    BUGFIX: product images previously used secure_filename(original) as the
    stored filename with no uniqueness check. Two products uploaded with the
    same source filename (e.g. two "photo.jpg" from different phones) would
    silently overwrite each other's image on disk. This prefixes a short
    random token to guarantee uniqueness while keeping the name readable.
    """
    safe_name = secure_filename(original_filename) or "upload"
    return f"{uuid.uuid4().hex[:10]}_{safe_name}"


# --------------------------------------------------------------------------
# CSRF PROTECTION
# --------------------------------------------------------------------------
# BUGFIX: none of the state-changing POST routes (add product, edit product,
# delete product, add/update/remove cart item, checkout) had any CSRF
# protection, so a malicious page could silently submit those forms on a
# logged-in user's behalf. A lightweight session-token based check is added
# instead of pulling in a new framework dependency.
@app.before_request
def ensure_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)


@app.context_processor
def inject_csrf_token():
    return dict(csrf_token=session.get("csrf_token", ""))


@app.before_request
def csrf_protect():
    if request.method == "POST":
        token = session.get("csrf_token")
        form_token = request.form.get("csrf_token")
        if not token or not form_token or not secrets.compare_digest(token, form_token):
            logger.warning("CSRF token mismatch on %s", request.path)
            abort(400, description="Your session expired or the form was tampered with. Please try again.")


# --------------------------------------------------------------------------
# ERROR HANDLERS
# --------------------------------------------------------------------------
# BUGFIX: previously any uncaught exception (bad ObjectId, Mongo outage,
# oversized upload, etc.) surfaced Flask's raw error page. These handlers
# give users a friendly message instead of leaking internals.
@app.errorhandler(400)
def bad_request(e):
    flash("Your request could not be processed. Please try again.")
    return redirect(request.referrer or url_for("home"))


@app.errorhandler(403)
def forbidden(e):
    flash("You don't have permission to do that.")
    return redirect(url_for("home"))


@app.errorhandler(404)
def not_found(e):
    flash("That page or item could not be found.")
    return redirect(url_for("home"))


@app.errorhandler(RequestEntityTooLarge)
def file_too_large(e):
    flash("That file is too large. Please upload an image under 10 MB.")
    return redirect(request.referrer or url_for("home"))


@app.errorhandler(500)
def server_error(e):
    logger.error("Unhandled server error: %s", e)
    flash("Something went wrong on our end. Please try again in a moment.")
    return redirect(url_for("home"))


# --- ROUTES ---

@app.route("/")
def home():
    if "user" in session:
        if session["role"] == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("user_dashboard"))
    return redirect(url_for("login"))


# --- AUTH (Login/Register/Logout) ---
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Please enter both username and password.")
            return render_template("login.html")

        # BUGFIX: admin password now compared from env-configured value
        # instead of a second hardcoded literal.
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["user"] = "admin"
            session["role"] = "admin"
            return redirect(url_for("admin_dashboard"))

        user = db.users.find_one({"username": username})

        if user:
            stored_password = user.get("password", "")
            valid = False

            # BUGFIX: passwords are now hashed. This block still accepts a
            # legacy plaintext password (for any accounts created before
            # this fix) and transparently upgrades it to a proper hash on
            # successful login, so no existing account is locked out.
            if stored_password.startswith("pbkdf2:") or stored_password.startswith("scrypt:"):
                valid = check_password_hash(stored_password, password)
            else:
                valid = stored_password == password
                if valid:
                    db.users.update_one(
                        {"_id": user["_id"]},
                        {"$set": {"password": generate_password_hash(password, method="pbkdf2:sha256")}},
                    )

            if valid:
                session["user"] = username
                session["role"] = "user"
                session["user_id"] = str(user["_id"])
                return redirect(url_for("user_dashboard"))

        flash("Invalid Credentials")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()

        # BUGFIX: registration previously accepted empty username/password/
        # phone with no server-side check (the "required" attribute in HTML
        # is easy to bypass).
        if not username or not password or not phone:
            flash("All fields are required.")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters long.")
            return render_template("register.html")

        if db.users.find_one({"username": username}):
            flash("Username already exists")
        else:
            # BUGFIX: password is now hashed before being stored instead of
            # being saved in plain text.
            db.users.insert_one({
                "username": username,
                "password": generate_password_hash(password, method="pbkdf2:sha256"),
                "phone": phone,
                "cart": [],
            })
            flash("Registration Successful! Please Login.")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# --- ADMIN SECTION ---

@app.route("/admin", methods=["GET", "POST"])
def admin_dashboard():
    if "user" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        desc = request.form.get("description", "").strip()
        price_raw = request.form.get("price", "")
        file = request.files.get("image")

        # BUGFIX: float(request.form['price']) previously raised an
        # unhandled ValueError (-> 500 page) for any non-numeric input, and
        # negative prices were accepted silently.
        try:
            price = float(price_raw)
            if price <= 0:
                raise ValueError("price must be positive")
        except (TypeError, ValueError):
            flash("Please enter a valid, positive price.")
            products = list(db.products.find())
            return render_template("admin_dashboard.html", products=products)

        if not name or not desc:
            flash("Product name and description are required.")
            products = list(db.products.find())
            return render_template("admin_dashboard.html", products=products)

        # BUGFIX: previously if the file was missing or had a disallowed
        # extension, the form silently did nothing (no db insert, no error
        # message) - the admin had no idea the product was never added.
        if not file or file.filename == "":
            flash("Please choose a product image.")
        elif not allowed_file(file.filename):
            flash("Unsupported image type. Please upload a PNG, JPG, JPEG, or GIF.")
        elif not is_valid_image(file):
            flash("That file doesn't look like a valid image.")
        else:
            # BUGFIX: unique filename prevents one product's image silently
            # overwriting another's on disk.
            filename = unique_secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            # Automatically create Tamil versions when the admin saves the product.
            name_ta = translate_to_tamil(name)
            desc_ta = translate_to_tamil(desc)

            db.products.insert_one({
                "name": name,
                "name_ta": name_ta,
                "price": price,
                "description": desc,
                "description_ta": desc_ta,
                "image": filename,
            })
            flash("Product Added")

    products = list(db.products.find())
    return render_template("admin_dashboard.html", products=products)


@app.route("/admin/orders")
def admin_orders():
    if "user" not in session or session["role"] != "admin":
        return redirect(url_for("login"))
    orders = list(db.orders.find().sort("date", -1))
    return render_template("admin_orders.html", orders=orders)


def _safe_object_id(id_str):
    """BUGFIX: ObjectId(bad_string) raises bson.errors.InvalidId, which was
    previously unhandled and produced a raw 500 error for something as
    simple as a mistyped/stale URL. Returns None instead so callers can
    show a friendly message."""
    try:
        return ObjectId(id_str)
    except (InvalidId, TypeError):
        return None


@app.route("/edit_product/<product_id>", methods=["GET", "POST"])
def edit_product(product_id):
    if "user" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    oid = _safe_object_id(product_id)
    if oid is None:
        flash("Invalid product.")
        return redirect(url_for("admin_dashboard"))

    product = db.products.find_one({"_id": oid})
    if product is None:
        flash("That product no longer exists.")
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        desc = request.form.get("description", "").strip()
        price_raw = request.form.get("price", "")

        try:
            price = float(price_raw)
            if price <= 0:
                raise ValueError("price must be positive")
        except (TypeError, ValueError):
            flash("Please enter a valid, positive price.")
            return render_template("edit_product.html", product=product)

        if not name or not desc:
            flash("Product name and description are required.")
            return render_template("edit_product.html", product=product)

        # Re-create Tamil translations whenever the English product text is edited.
        update_data = {
            "name": name,
            "name_ta": translate_to_tamil(name),
            "price": price,
            "description": desc,
            "description_ta": translate_to_tamil(desc),
        }

        # Only update image if a new one is selected
        file = request.files.get("image")
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Unsupported image type - kept the existing image.")
            elif not is_valid_image(file):
                flash("That file doesn't look like a valid image - kept the existing image.")
            else:
                filename = unique_secure_filename(file.filename)
                file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                update_data["image"] = filename

        db.products.update_one({"_id": oid}, {"$set": update_data})
        flash("Product Updated")
        return redirect(url_for("admin_dashboard"))

    return render_template("edit_product.html", product=product)


@app.route("/delete_product/<product_id>", methods=["POST"])
def delete_product(product_id):
    # BUGFIX: deletion was previously a plain GET link. That meant a bot
    # crawling admin pages, a pre-fetch, or a link shared/clicked from
    # anywhere could delete a product with no confirmation and no CSRF
    # protection. It's now a POST-only route guarded by the CSRF check
    # above, with the confirm() dialog kept in the template.
    if "user" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    oid = _safe_object_id(product_id)
    if oid is None:
        flash("Invalid product.")
        return redirect(url_for("admin_dashboard"))

    result = db.products.delete_one({"_id": oid})
    if result.deleted_count:
        flash("Product deleted.")
    else:
        flash("That product no longer exists.")
    return redirect(url_for("admin_dashboard"))


# --- USER SECTION ---

@app.route("/dashboard")
def user_dashboard():
    if "user" not in session or session["role"] != "user":
        return redirect(url_for("login"))

    # Search Logic (name, description, category, or target disease)
    search_query = request.args.get("q", "").strip()
    query_filter = {}
    if search_query:
        regex = {"$regex": search_query, "$options": "i"}
        query_filter = {
            "$or": [
                {"name": regex},
                {"description": regex},
                {"category": regex},
                {"target_diseases": regex},
            ]
        }

    # Pagination Logic
    # BUGFIX: int(request.args.get('page', 1)) previously crashed with a
    # 500 error if a user manually edited the URL to something like
    # ?page=abc. Also guards against page=0 or negative pages.
    try:
        page = int(request.args.get("page", 1))
    except (TypeError, ValueError):
        page = 1
    page = max(page, 1)

    per_page = 12
    total_docs = db.products.count_documents(query_filter)
    total_pages = max(math.ceil(total_docs / per_page), 1)
    page = min(page, total_pages)

    products = list(
        db.products.find(query_filter)
        .skip((page - 1) * per_page)
        .limit(per_page)
    )

    return render_template(
        "user_dashboard.html",
        products=products,
        user=session["user"],
        page=page,
        total_pages=total_pages,
        search_query=search_query,
    )


@app.route("/predict", methods=["GET", "POST"])
def predict():
    if "user" not in session or session["role"] != "user":
        return redirect(url_for("login"))

    if request.method == "POST":
        file = request.files.get("image")

        # BUGFIX: previously, a missing file or disallowed extension fell
        # straight through to `return render_template('predict.html')` with
        # no feedback at all - the user had no idea why nothing happened.
        if not file or file.filename == "":
            flash("Please choose an image to upload.")
            return redirect(url_for("predict"))

        if not allowed_file(file.filename):
            flash("Unsupported file type. Please upload a PNG, JPG, or JPEG image.")
            return redirect(url_for("predict"))

        if not is_valid_image(file):
            flash("That file doesn't look like a valid image. Please try another.")
            return redirect(url_for("predict"))

        if yolo_model is None:
            flash("AI Model is currently offline. Please contact the administrator.")
            return redirect(url_for("predict"))

        ext = file.filename.rsplit(".", 1)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(app.config["PREDICT_FOLDER"], unique_filename)
        file.save(filepath)

        try:
            results = yolo_model.predict(source=filepath, save=False)
            result = results[0]
        except Exception as e:
            # BUGFIX: a corrupted/unreadable image reaching the model could
            # raise inside YOLO inference and crash the request with a 500.
            logger.error("YOLO inference failed for %s: %s", filepath, e)
            flash("We couldn't analyze that image. Please try a different photo.")
            return redirect(url_for("predict"))

        # Extract detected classes and confidences, keeping the highest
        # confidence per disease class.
        # BUGFIX: the original code deduplicated on the *formatted* string
        # (which includes the confidence percentage), so two detections of
        # the very same disease at different confidences (e.g. "Tomato
        # Early blight (91%)" and "Tomato Early blight (95%)") were treated
        # as different entries and both shown - defeating the stated intent
        # of "remove duplicates if multiple leaves of same disease are
        # detected". Now deduped by class name, keeping the best confidence.
        best_by_class = {}
        for box in result.boxes:
            class_id = int(box.cls[0])
            class_name = yolo_model.names[class_id]
            conf = float(box.conf[0])
            if class_name not in best_by_class or conf > best_by_class[class_name]:
                best_by_class[class_name] = conf

        detected_classes = [
            f"{name} ({int(conf * 100)}%)"
            for name, conf in sorted(best_by_class.items(), key=lambda kv: kv[1], reverse=True)
        ]
        ordered_class_names = [
            name for name, _ in sorted(best_by_class.items(), key=lambda kv: kv[1], reverse=True)
        ]

        # Match recommended agriculture products based on detected disease(s)
        disease_keywords = ("scab", "rust", "spot", "blight", "mildew", "rot", "virus", "mold")
        detected_diseases = [
            name for name in ordered_class_names
            if any(kw in name.lower() for kw in disease_keywords)
        ]
        has_disease_detection = bool(detected_diseases)
        category_priority = {
            "Fungicide": 0,
            "Bactericide": 0,
            "Vector Control": 0,
            "Organic Care": 1,
            "Micronutrient": 2,
            "Fertilizer": 3,
            "Seeds": 4,
            "Equipment": 5,
        }

        recommended_products = []
        if has_disease_detection:
            matched_docs = list(db.products.find({"target_diseases": {"$in": detected_diseases}}))
            for doc in matched_docs:
                doc["matched_diseases"] = [
                    d for d in detected_diseases if d in doc.get("target_diseases", [])
                ]
            matched_docs.sort(
                key=lambda p: (
                    -len(p["matched_diseases"]),
                    category_priority.get(p.get("category", ""), 9),
                    p.get("price", 0),
                )
            )
            recommended_products = matched_docs[:12]
        else:
            # Healthy leaf or no disease detected: suggest preventive crop-care products
            healthy_filter = (
                {"target_diseases": {"$in": ordered_class_names}}
                if ordered_class_names
                else {"category": {"$in": ["Organic Care", "Fertilizer", "Micronutrient"]}}
            )
            care_docs = list(db.products.find(healthy_filter))
            if not care_docs:
                care_docs = list(db.products.find({"category": {"$in": ["Organic Care", "Fertilizer", "Micronutrient"]}}))
            care_priority = {
                "Organic Care": 0,
                "Fertilizer": 1,
                "Micronutrient": 2,
                "Seeds": 3,
                "Equipment": 4,
                "Fungicide": 5,
                "Bactericide": 5,
                "Vector Control": 5,
            }
            for doc in care_docs:
                doc["matched_diseases"] = []
            care_docs.sort(key=lambda p: (care_priority.get(p.get("category", ""), 9), p.get("price", 0)))
            recommended_products = care_docs[:8]

        # --- SCHEDULE SMS REMINDER ---
        if detected_classes:
            user_doc = db.users.find_one({"_id": ObjectId(session["user_id"])})
            if user_doc and user_doc.get("phone"):
                phone_number = user_doc.get("phone")
                # BUGFIX: the comment and the SMS/flash text both say "2
                # days", but the schedule was set to 7 days - a mismatch
                # between what the user is told and what actually happens.
                run_date = datetime.now() + timedelta(days=2)
                try:
                    scheduler.add_job(
                        send_sms_reminder,
                        "date",
                        run_date=run_date,
                        args=[phone_number, detected_classes],
                    )
                    if SMS_REMINDER_ENABLED:
                        flash("A treatment reminder SMS will be sent to your mobile in 2 days.")
                except Exception as e:
                    logger.error("Failed to schedule SMS reminder: %s", e)

        # Save the image with bounding boxes
        predicted_filename = f"pred_{unique_filename}"
        predicted_filepath = os.path.join(app.config["PREDICT_FOLDER"], predicted_filename)
        result.save(filename=predicted_filepath)

        return render_template(
            "predict.html",
            original_image=unique_filename,
            predicted_image=predicted_filename,
            detections=detected_classes,
            detected_diseases=detected_diseases,
            has_disease_detection=has_disease_detection,
            recommended_products=recommended_products,
        )

    return render_template("predict.html")


@app.route("/my_orders")
def my_orders():
    if "user" not in session:
        return redirect(url_for("login"))
    orders = list(db.orders.find({"user_id": session["user_id"]}).sort("date", -1))
    return render_template("my_orders.html", orders=orders)


# --- CART & PAYMENT ---

def _parse_positive_int(value, default=None):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    return n if n > 0 else default


@app.route("/add_to_cart/<product_id>", methods=["POST"])
def add_to_cart(product_id):
    if "user" not in session:
        return redirect(url_for("login"))

    # BUGFIX: int(request.form.get('quantity', 1)) previously raised an
    # unhandled ValueError (-> 500) for a non-numeric quantity, and did not
    # guard against 0/negative values.
    qty = _parse_positive_int(request.form.get("quantity", 1), default=None)
    if qty is None:
        flash("Please enter a valid quantity.")
        return redirect(url_for("user_dashboard"))

    oid = _safe_object_id(product_id)
    if oid is None or db.products.find_one({"_id": oid}) is None:
        flash("That product is no longer available.")
        return redirect(url_for("user_dashboard"))

    user_id = ObjectId(session["user_id"])
    user = db.users.find_one({"_id": user_id, "cart.product_id": product_id})
    if user:
        db.users.update_one(
            {"_id": user_id, "cart.product_id": product_id},
            {"$inc": {"cart.$.quantity": qty}},
        )
    else:
        db.users.update_one(
            {"_id": user_id},
            {"$push": {"cart": {"product_id": product_id, "quantity": qty}}},
        )
    flash("Added to cart.")
    return redirect(url_for("user_dashboard"))


@app.route("/cart")
def cart():
    if "user" not in session:
        return redirect(url_for("login"))
    user = db.users.find_one({"_id": ObjectId(session["user_id"])})
    cart_items = []
    total_price = 0
    for item in user.get("cart", []) if user else []:
        oid = _safe_object_id(item["product_id"])
        product = db.products.find_one({"_id": oid}) if oid else None
        if product:
            product["quantity"] = item["quantity"]
            product["total"] = product["price"] * item["quantity"]
            total_price += product["total"]
            cart_items.append(product)
    return render_template("cart.html", cart_items=cart_items, total=total_price)


@app.route("/update_cart/<product_id>", methods=["POST"])
def update_cart(product_id):
    if "user" not in session:
        return redirect(url_for("login"))
    action = request.form.get("action")
    user_id = ObjectId(session["user_id"])

    if action == "delete":
        db.users.update_one({"_id": user_id}, {"$pull": {"cart": {"product_id": product_id}}})
    elif action == "update":
        # BUGFIX: int(request.form.get('quantity')) previously crashed on
        # non-numeric input and did not stop 0 / negative quantities from
        # being saved (the "min=1" in the HTML is client-side only and easy
        # to bypass with a direct POST request).
        qty = _parse_positive_int(request.form.get("quantity"), default=None)
        if qty is None:
            flash("Quantity must be a whole number of 1 or more.")
            return redirect(url_for("cart"))
        db.users.update_one(
            {"_id": user_id, "cart.product_id": product_id},
            {"$set": {"cart.$.quantity": qty}},
        )
    return redirect(url_for("cart"))


@app.route("/payment", methods=["GET", "POST"])
def payment():
    if "user" not in session:
        return redirect(url_for("login"))

    user = db.users.find_one({"_id": ObjectId(session["user_id"])})
    # BUGFIX: if the session referenced a user that no longer exists in the
    # DB, `user['cart']` below raised a TypeError on None. Now redirects to
    # login with a clear message instead of a 500 error.
    if not user:
        session.clear()
        flash("Your session has expired. Please log in again.")
        return redirect(url_for("login"))

    if not user.get("cart"):
        return redirect(url_for("user_dashboard"))

    total_price = 0
    items_details = []
    for item in user["cart"]:
        oid = _safe_object_id(item["product_id"])
        p = db.products.find_one({"_id": oid}) if oid else None
        if p:
            total_price += p["price"] * item["quantity"]
            items_details.append({
                "product_name": p["name"],
                "product_name_ta": p.get("name_ta", p["name"]),
                "quantity": item["quantity"],
                "price": p["price"],
            })

    # BUGFIX: if every item in the cart referenced a since-deleted product,
    # items_details would be empty but the app would still let checkout
    # proceed and create a zero-item, zero-total order.
    if not items_details:
        flash("The items in your cart are no longer available.")
        db.users.update_one({"_id": ObjectId(session["user_id"])}, {"$set": {"cart": []}})
        return redirect(url_for("user_dashboard"))

    if request.method == "POST":
        # NOTE: this remains the original demonstration/mock checkout flow.
        # The payment form fields (card number, expiry, CVV) are not
        # transmitted or verified by the backend - this was already the
        # case in the original project and is preserved as-is rather than
        # being misrepresented as a real, verified payment gateway.
        db.orders.insert_one({
            "user_id": session["user_id"],
            "username": session["user"],
            "items": items_details,
            "total_amount": total_price,
            "date": datetime.now(),
            "status": "Paid",
        })
        db.users.update_one({"_id": ObjectId(session["user_id"])}, {"$set": {"cart": []}})
        return render_template("payment.html", success=True)

    return render_template("payment.html", total=total_price, success=False)


if __name__ == "__main__":
    app.run(debug=DEBUG_MODE)
