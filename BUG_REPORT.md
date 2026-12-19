# AgroNest (Plant Disease Detection + Agriculture E-Commerce) — Bug Report & Fix Summary

## A. Architecture (unchanged)

```
User
 ↓
HTML Templates (Jinja2, templates/)
 ↓
Flask Routes (app.py)
 ↓
MongoDB (agri_shop_db: users, products, orders)
 ↓
YOLOv8 model (best.pt, loaded once at startup)
 ↓
Rendered result / redirect
```

Entry point: `app.py`. Auth: session-based, no separate roles table — `role`
is set in the Flask session at login time (`admin` is a special-cased
username/password pair; everyone else is a `user` document in
`db.users`). Uploads go to `static/uploads/` (product images) and
`static/predictions/` (leaf photos + YOLO-annotated results). None of this
was changed — only bugs inside these components were fixed.

---

## B. Bug Report

| ID | File | Function/Route | Problem | Severity | Fix |
|----|------|-----------------|---------|----------|-----|
| 1 | app.py | module level | Twilio Account SID/Auth Token hardcoded in source | 🔴 Critical | Moved to `.env` via `python-dotenv`; **see note below — rotate these in Twilio** |
| 2 | app.py | `register`/`login` | Passwords stored & compared in plain text | 🔴 Critical | Hash with `werkzeug.security.generate_password_hash`; legacy plaintext accounts auto-upgrade to a hash on next successful login |
| 3 | app.py | module level | `app.secret_key = 'your_secret_key_here'` hardcoded, guessable | 🔴 Critical | Read from `SECRET_KEY` env var, random fallback if unset |
| 4 | app.py | `login` | Admin password `'admin123'` hardcoded as a literal in the comparison | 🟠 High | Moved to `ADMIN_USERNAME`/`ADMIN_PASSWORD` env vars (same defaults, so behavior is unchanged unless configured) |
| 5 | app.py | none — missing | No CSRF protection on any POST form (add/edit/delete product, cart, checkout, login, register) | 🟠 High | Session-token CSRF check added (`before_request` + hidden `csrf_token` field in every form) |
| 6 | app.py / admin_dashboard.html | `delete_product` | Deletion was a plain `GET` link — a crawler, pre-fetcher, or shared link could delete a product with no confirmation and no CSRF check | 🟠 High | Route changed to `POST`-only; template now submits a small form (keeps the existing `confirm()` dialog) |
| 7 | app.py | `admin_dashboard` (add product) | If the uploaded file was missing or had a disallowed extension, the product was **silently not added** — no error, no flash message | 🟠 High | Explicit validation branch with a clear flash message for missing file / bad type / invalid content |
| 8 | app.py | `admin_dashboard`/`edit_product` | `float(request.form['price'])` unguarded — non-numeric price crashed the request (500); negative prices were accepted | 🟠 High | `try/except` with a friendly message; price must be `> 0` |
| 9 | app.py | `update_cart` | `int(request.form.get('quantity'))` unguarded — non-numeric quantity crashed (500); the `min="1"` on the `<input>` is client-side only, so a direct POST could set quantity to `0` or negative | 🟠 High | Safe parsing helper, rejects anything that isn't a positive whole number, flashes a message instead of saving |
| 10 | app.py | `add_to_cart` | Same unguarded `int(...)` issue as #9 | 🟠 High | Same safe-parsing fix |
| 11 | app.py | `edit_product`, `delete_product` | `ObjectId(product_id)` raises `InvalidId` for a malformed/stale URL — unhandled, 500 error | 🟠 High | `_safe_object_id()` helper returns `None` on bad input; routes now flash "Invalid product" and redirect instead of crashing |
| 12 | app.py | `payment` | If the session's `user_id` pointed to a user no longer in the DB, `user['cart']` raised `TypeError` on `None` (500) | 🟠 High | Explicit `if not user:` check → clears session, redirects to login with a message |
| 13 | app.py | `payment` | If every product in the cart had since been deleted, checkout still proceeded and created a ₹0 / empty-item order | 🟡 Medium | Detects an empty `items_details` list, clears the stale cart, and redirects with a message instead of creating a bogus order |
| 14 | app.py | `predict` | Dedup logic used `list(set(detected_classes))`, but each string already included the confidence percentage (e.g. `"Tomato Early blight (91%)"` vs `"...(95%)"`), so the *same* disease detected twice at different confidences was **not** deduplicated — defeating the code's own stated purpose | 🟡 Medium | Dedup now keyed on the disease **class name**, keeping the highest confidence per class |
| 15 | app.py | `predict` | SMS reminder body and the on-screen flash message both say **"2 days"**, but `run_date = datetime.now() + timedelta(days=7)` actually scheduled it 5 days later than promised | 🟡 Medium | Changed to `timedelta(days=2)` to match the stated behavior |
| 16 | app.py | `predict` | Missing/invalid uploaded file silently fell through to re-rendering a blank form with **no explanation** to the user | 🟡 Medium | Explicit flash messages for "no file", "unsupported type", and "unreadable image" |
| 17 | app.py | `admin_dashboard`/`edit_product` (uploads) | `allowed_file()` only checked the filename extension — a non-image file renamed to `photo.jpg` would be saved and served as if it were a real product image | 🟡 Medium | `is_valid_image()` opens and verifies the actual file content with Pillow before saving, for both product images and prediction uploads |
| 18 | app.py | `admin_dashboard`/`edit_product` (uploads) | Product images were saved as `secure_filename(original_name)` with no uniqueness check — two products uploaded with the same source filename would silently overwrite each other's image on disk | 🟡 Medium | `unique_secure_filename()` prefixes a short random token to guarantee no collisions |
| 19 | app.py | module level | No `MAX_CONTENT_LENGTH` — a user could upload an arbitrarily large file (memory/disk exhaustion risk) | 🟡 Medium | Capped at 10 MB with a friendly "file too large" error page |
| 20 | app.py | `register` | No server-side check for empty fields or minimum password length (the HTML `required` attribute is easy to bypass) | 🟡 Medium | Added server-side validation (all fields required, password ≥ 6 characters) |
| 21 | app.py | `user_dashboard` | `int(request.args.get('page', 1))` crashed on a non-numeric `?page=` query string; page numbers beyond the last page or `≤0` weren't clamped | 🔵 Low | Safe parsing + clamped to `[1, total_pages]` |
| 22 | app.py | module level | `app.run(debug=True)` hardcoded — Flask's interactive debugger (remote code execution risk) would be exposed if this were ever deployed as-is | 🔵 Low | Controlled by `FLASK_DEBUG` env var (defaults to on, for local dev, exactly like before, but is now one setting away from being turned off for deployment) |
| 23 | app.py | module level | No logging — only scattered `print()` calls, some of which would print phone numbers/errors to stdout | 🔵 Low | Standard `logging` module with `INFO`/`WARNING`/`ERROR` levels; phone numbers no longer written to logs on failure |
| 24 | app.py | module level | No handling for a MongoDB outage at startup — every route would throw a raw connection-refused traceback | 🔵 Low | Startup ping + logged error; global `500` handler now shows a friendly message instead of a stack trace for any unexpected server error |

**Not changed (working as intended / out of scope):**
- The payment page is a **mock checkout** — no real gateway, card fields are never read or verified by the backend. This was true in the original project and is preserved as-is; the code now has a comment making that explicit so it's never mistaken for a real, verified payment flow.
- There is no "stock/inventory count" field in the product model in the original design, so there was nothing to validate cart quantity against — this wasn't a bug to fix, just a feature that was never part of the original schema. (Quantity is still validated to be a sane positive integer — see #9/#10.)
- YOLOv8 model loading, inference call, and bounding-box result image saving are unchanged — the model was already loaded once at startup and reused, not reloaded per request.
- CSS/visual design is byte-for-byte identical to the original `style.css`.

---

## C. Fixed Code

Changed files:
- `app.py` — rewritten with the fixes above (same routes, same overall structure)
- `templates/admin_dashboard.html` — CSRF token added to both forms; delete button converted from a `GET` link to a `POST` form
- `templates/cart.html`, `edit_product.html`, `login.html`, `payment.html`, `predict.html`, `register.html`, `user_dashboard.html` — CSRF hidden input added to each existing form (no other changes)
- `static/css/style.css` — **unchanged**
- All other templates (`base.html`, `admin_orders.html`, `my_orders.html`) — **unchanged** (no bugs found)
- New: `.env.example`, `requirements.txt`

---

## D. Testing Report

All tests below were run against the fixed code using Flask's test client
and an in-memory MongoDB (`mongomock`), with the real YOLO/Twilio libraries
stubbed out (no GPU/network in this sandbox) so the route logic itself
could be exercised end-to-end.

| Feature | Test Case | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| Registration | Password under 6 chars | Rejected with message, no user created | Rejected with "at least 6 characters" message | ✅ Pass |
| Registration | Valid data | User created, password stored hashed | User created; password starts with `pbkdf2:` | ✅ Pass |
| CSRF | POST `/login` with no `csrf_token` | Request rejected | `400 Bad Request` | ✅ Pass |
| Login | Valid credentials + CSRF token | Redirect to dashboard | Redirected, dashboard content present | ✅ Pass |
| Admin login | `admin` / configured admin password | Redirect to admin dashboard | Redirected, "Admin Dashboard" present | ✅ Pass |
| Add product | Non-numeric price | Rejected, no DB insert | "valid, positive price" message, 0 products in DB | ✅ Pass |
| Add product | Valid data + real PNG | Product saved and listed | "Product Added" message, 1 product in DB | ✅ Pass |
| Add product | Text file renamed to `.jpg` | Rejected as invalid image, no DB insert | "doesn't look like a valid image" message, product count unchanged | ✅ Pass |
| Cart | Add valid product to cart | Cart quantity updates | "Added to cart" message | ✅ Pass |
| Cart | Directly POST quantity `-5` to `/update_cart` (bypassing the HTML `min="1"`) | Rejected, quantity unchanged | "Quantity must be a whole number of 1 or more"; quantity stayed at 2 | ✅ Pass |
| Edit product | Malformed `product_id` in URL | Friendly redirect, no crash | "Invalid product" message, `200 OK` | ✅ Pass |
| Checkout | POST `/payment` with items in cart | Order created, cart cleared, success page shown | Order in DB, cart emptied, "Payment Successful" shown | ✅ Pass |
| Delete product | `GET /delete_product/<id>` (old vulnerable method) | No longer allowed | `405 Method Not Allowed` | ✅ Pass |
| Templates | Every template (`base`, `login`, `register`, `admin_dashboard`, `admin_orders`, `edit_product`, `cart`, `payment` ×2, `predict` ×2, `my_orders`, `user_dashboard`) rendered with the real Flask app's routes/`url_for` | Renders without a Jinja/`url_for` error | All 13 renders succeeded | ✅ Pass |
| Syntax | `python -m py_compile app.py` | No syntax errors | Compiles cleanly | ✅ Pass |

**Not independently re-tested in this sandbox** (no GPU/model weights loaded
here, no live Mongo/Twilio available): the actual YOLO inference call and
real SMS delivery. Their surrounding code paths (error handling, dedup
logic, scheduling) were verified by code review and unit-level checks, but
you should do one real end-to-end prediction + SMS test in your own
environment before relying on it.

---

## E. Security Improvements
- Removed hardcoded Twilio credentials, Flask secret key, and (partially) the admin password from source code — all now environment-driven.
- Passwords are hashed (`pbkdf2`/`scrypt` via Werkzeug) instead of stored in plain text, with automatic transparent upgrade for any existing plaintext accounts.
- Added CSRF protection to all 10 state-changing POST forms.
- Product deletion changed from an unauthenticated-by-link `GET` route to a `POST`-only route.
- Uploaded files are now verified to actually be images (not just checked by extension) before being saved and served.
- Upload size is capped (10 MB) to prevent large-file abuse.
- Errors no longer leak raw stack traces to the browser (custom 400/403/404/413/500 handlers).

## ⚠️ Action needed from you
The original `app.py` contained what looks like a **real Twilio Account SID
and Auth Token** hardcoded directly in the file. If this project was ever
pushed to GitHub, shared, or is otherwise not fully private, **please
rotate/regenerate these credentials in your Twilio console immediately** —
having them in source code once is enough for them to be considered
compromised, even after removing them from the code going forward.

## F. Performance Improvements
- No change needed to YOLO model loading — it was already loaded once at startup and reused (contrary to a common anti-pattern, this project already did it correctly).
- MongoDB connection now does a startup `ping` with a 5s timeout instead of failing unpredictably deep inside a request.

## G. UI/UX Improvements (only what was necessary)
- Clear flash messages now appear for previously-silent failures: missing/invalid product image, invalid price, invalid cart quantity, invalid/expired product link, expired session at checkout.
- Delete-product button behavior is unchanged from the user's point of view (same confirm dialog, same button placement) — only the underlying HTTP method changed.
- No colors, fonts, layout, or spacing were touched anywhere.

## H. Final Project Flow (unchanged, now hardened)
```
Registration → Login → Dashboard → Disease Detection (YOLOv8)
→ Product Shopping → Cart → Checkout (mock payment) → Orders
→ Admin: Product Management → Order Management
```

---

## Setup Notes
1. `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and fill in real values (MongoDB URI, a random `SECRET_KEY`, Twilio credentials if you want SMS reminders, admin credentials).
3. Make sure MongoDB is running and reachable at `MONGO_URI`.
4. `best.pt` and `data.yaml` are unchanged from your original project.
5. Run with `python app.py`.
