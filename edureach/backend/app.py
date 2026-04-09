"""
EduReach Institute — FAQ System Backend
Flask + MySQL (mysql-connector-python)
"""

from flask import Flask, request, jsonify, g
from flask_cors import CORS
import mysql.connector
import bcrypt
import secrets
import os
from datetime import datetime, timedelta
from functools import wraps
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

# ─────────────────────────────────────────────────────────────
#  DATABASE
# ─────────────────────────────────────────────────────────────

DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     int(os.getenv("DB_PORT", 3306)),
    "user":     os.getenv("DB_USER",     "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME",     "edureach_faq"),
    "charset":  "utf8mb4",
    "autocommit": False,
}


def get_db():
    """Return a thread-local database connection."""
    if "db" not in g:
        g.db = mysql.connector.connect(**DB_CONFIG)
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None and db.is_connected():
        db.close()


def query(sql, params=None, fetchone=False, commit=False):
    """Execute a query and return results."""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute(sql, params or ())
    if commit:
        db.commit()
        return cursor.lastrowid
    if fetchone:
        return cursor.fetchone()
    return cursor.fetchall()


# ─────────────────────────────────────────────────────────────
#  AUTH HELPERS
# ─────────────────────────────────────────────────────────────

def generate_token():
    return secrets.token_hex(32)


def require_auth(f):
    """Decorator that validates admin Bearer token."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"error": "Unauthorized"}), 401
        token = auth.split(" ", 1)[1]
        session = query(
            """SELECT s.admin_id, a.name, a.email, a.role
               FROM admin_sessions s
               JOIN admins a ON a.id = s.admin_id
               WHERE s.token = %s AND s.expires_at > NOW() AND a.is_active = 1""",
            (token,), fetchone=True
        )
        if not session:
            return jsonify({"error": "Invalid or expired token"}), 401
        g.admin = session
        return f(*args, **kwargs)
    return decorated


def require_super(f):
    """Decorator that requires super-admin role."""
    @wraps(f)
    @require_auth
    def decorated(*args, **kwargs):
        if g.admin["role"] != "super":
            return jsonify({"error": "Forbidden — super admin only"}), 403
        return f(*args, **kwargs)
    return decorated


def client_ip():
    return request.headers.get("X-Forwarded-For", request.remote_addr)


# ─────────────────────────────────────────────────────────────
#  HEALTH CHECK
# ─────────────────────────────────────────────────────────────

@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "service": "EduReach FAQ API"})


# ─────────────────────────────────────────────────────────────
#  AUTH ROUTES
# ─────────────────────────────────────────────────────────────

@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email    = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "").encode()

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    admin = query(
        "SELECT * FROM admins WHERE email=%s AND is_active=1",
        (email,), fetchone=True
    )
    if not admin:
        return jsonify({"error": "Invalid credentials"}), 401

    if not bcrypt.checkpw(password, admin["password_hash"].encode()):
        return jsonify({"error": "Invalid credentials"}), 401

    token      = generate_token()
    expires_at = datetime.utcnow() + timedelta(hours=12)

    query(
        "INSERT INTO admin_sessions (admin_id, token, expires_at) VALUES (%s,%s,%s)",
        (admin["id"], token, expires_at), commit=True
    )

    return jsonify({
        "token":   token,
        "expires": expires_at.isoformat(),
        "admin":   {"id": admin["id"], "name": admin["name"],
                    "email": admin["email"], "role": admin["role"]}
    })


@app.route("/api/auth/logout", methods=["POST"])
@require_auth
def logout():
    auth  = request.headers.get("Authorization", "")
    token = auth.split(" ", 1)[1]
    query("DELETE FROM admin_sessions WHERE token=%s", (token,), commit=True)
    return jsonify({"message": "Logged out"})


@app.route("/api/auth/me")
@require_auth
def me():
    return jsonify(g.admin)


# ─────────────────────────────────────────────────────────────
#  PUBLIC — CATEGORIES  (no auth needed)
# ─────────────────────────────────────────────────────────────

@app.route("/api/categories")
def get_categories():
    rows = query(
        "SELECT id, name, slug, icon, sort_order "
        "FROM categories WHERE is_active=1 ORDER BY sort_order"
    )
    return jsonify(rows)


# ─────────────────────────────────────────────────────────────
#  PUBLIC — QUESTIONS by category slug
# ─────────────────────────────────────────────────────────────

@app.route("/api/categories/<slug>/questions")
def get_questions(slug):
    cat = query(
        "SELECT id FROM categories WHERE slug=%s AND is_active=1",
        (slug,), fetchone=True
    )
    if not cat:
        return jsonify({"error": "Category not found"}), 404

    rows = query(
        "SELECT id, question, sort_order "
        "FROM qa_pairs "
        "WHERE category_id=%s AND status='live' "
        "ORDER BY sort_order",
        (cat["id"],)
    )
    return jsonify(rows)


# ─────────────────────────────────────────────────────────────
#  PUBLIC — ANSWER for a specific question id
# ─────────────────────────────────────────────────────────────

@app.route("/api/questions/<int:qa_id>/answer")
def get_answer(qa_id):
    row = query(
        """SELECT q.id, q.question, q.answer, q.tags,
                  c.name AS category_name, c.slug AS category_slug
           FROM qa_pairs q
           JOIN categories c ON c.id = q.category_id
           WHERE q.id=%s AND q.status='live' AND c.is_active=1""",
        (qa_id,), fetchone=True
    )
    if not row:
        return jsonify({"error": "Not found"}), 404

    # increment view count and log
    query(
        "UPDATE qa_pairs SET view_count=view_count+1 WHERE id=%s",
        (qa_id,), commit=True
    )
    query(
        "INSERT INTO query_log (qa_id, ip_address) VALUES (%s,%s)",
        (qa_id, client_ip()), commit=True
    )
    return jsonify(row)


# ─────────────────────────────────────────────────────────────
#  PUBLIC — FEEDBACK  (helpful / not helpful)
# ─────────────────────────────────────────────────────────────

@app.route("/api/questions/<int:qa_id>/feedback", methods=["POST"])
def submit_feedback(qa_id):
    data       = request.get_json(silent=True) or {}
    is_helpful = data.get("helpful")  # True / False

    if is_helpful is None:
        return jsonify({"error": "'helpful' field required (true/false)"}), 400

    row = query("SELECT id FROM qa_pairs WHERE id=%s AND status='live'",
                (qa_id,), fetchone=True)
    if not row:
        return jsonify({"error": "Question not found"}), 404

    col = "helpful_yes" if is_helpful else "helpful_no"
    query(f"UPDATE qa_pairs SET {col}={col}+1 WHERE id=%s",
          (qa_id,), commit=True)
    query(
        "INSERT INTO feedback_log (qa_id, is_helpful, ip_address) VALUES (%s,%s,%s)",
        (qa_id, 1 if is_helpful else 0, client_ip()), commit=True
    )
    return jsonify({"message": "Feedback recorded"})


# ─────────────────────────────────────────────────────────────
#  PUBLIC — SUBMIT "OTHER" QUERY
# ─────────────────────────────────────────────────────────────

@app.route("/api/queries/submit", methods=["POST"])
def submit_query():
    data = request.get_json(silent=True) or {}

    name     = (data.get("student_name") or "").strip()
    contact  = (data.get("contact")      or "").strip()
    hint     = (data.get("category_hint") or "").strip()
    text     = (data.get("query_text")   or "").strip()

    if not name:
        return jsonify({"error": "Student name is required"}), 400
    if not contact:
        return jsonify({"error": "Contact (phone/email) is required"}), 400
    if not text:
        return jsonify({"error": "Query text is required"}), 400
    if len(text) > 2000:
        return jsonify({"error": "Query too long (max 2000 chars)"}), 400

    new_id = query(
        """INSERT INTO pending_queries
           (student_name, contact, category_hint, query_text, ip_address)
           VALUES (%s,%s,%s,%s,%s)""",
        (name, contact, hint or None, text, client_ip()), commit=True
    )
    return jsonify({"message": "Query submitted successfully", "id": new_id}), 201


# ─────────────────────────────────────────────────────────────
#  ADMIN — DASHBOARD STATS
# ─────────────────────────────────────────────────────────────

@app.route("/api/admin/stats")
@require_auth
def admin_stats():
    total_cats = query("SELECT COUNT(*) AS n FROM categories WHERE is_active=1",
                       fetchone=True)["n"]
    total_qa   = query("SELECT COUNT(*) AS n FROM qa_pairs WHERE status='live'",
                       fetchone=True)["n"]
    pending    = query("SELECT COUNT(*) AS n FROM pending_queries WHERE status='new'",
                       fetchone=True)["n"]
    today      = query(
        "SELECT COUNT(*) AS n FROM query_log WHERE DATE(viewed_at)=CURDATE()",
        fetchone=True)["n"]
    yesterday  = query(
        "SELECT COUNT(*) AS n FROM query_log WHERE DATE(viewed_at)=CURDATE()-INTERVAL 1 DAY",
        fetchone=True)["n"]
    month_total = query(
        "SELECT COUNT(*) AS n FROM query_log WHERE viewed_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)",
        fetchone=True)["n"]

    # top categories by view count this month
    top_cats = query(
        """SELECT c.name, COUNT(ql.id) AS views
           FROM query_log ql
           JOIN qa_pairs q ON q.id = ql.qa_id
           JOIN categories c ON c.id = q.category_id
           WHERE ql.viewed_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
           GROUP BY c.id ORDER BY views DESC LIMIT 5"""
    )

    return jsonify({
        "total_categories": total_cats,
        "total_qa_pairs":   total_qa,
        "pending_queries":  pending,
        "queries_today":    today,
        "queries_yesterday": yesterday,
        "queries_this_month": month_total,
        "top_categories":   top_cats,
    })


# ─────────────────────────────────────────────────────────────
#  ADMIN — CATEGORIES CRUD
# ─────────────────────────────────────────────────────────────

@app.route("/api/admin/categories")
@require_auth
def admin_list_categories():
    rows = query(
        """SELECT c.*, COUNT(q.id) AS qa_count
           FROM categories c
           LEFT JOIN qa_pairs q ON q.category_id=c.id AND q.status='live'
           GROUP BY c.id ORDER BY c.sort_order"""
    )
    return jsonify(rows)


@app.route("/api/admin/categories", methods=["POST"])
@require_auth
def admin_add_category():
    data = request.get_json(silent=True) or {}
    name  = (data.get("name")  or "").strip()
    slug  = (data.get("slug")  or "").strip().lower().replace(" ", "-")
    icon  = (data.get("icon")  or "📋").strip()
    order = int(data.get("sort_order", 0))

    if not name or not slug:
        return jsonify({"error": "name and slug are required"}), 400

    existing = query("SELECT id FROM categories WHERE slug=%s", (slug,), fetchone=True)
    if existing:
        return jsonify({"error": "Slug already exists"}), 409

    new_id = query(
        "INSERT INTO categories (name, slug, icon, sort_order, created_by) VALUES (%s,%s,%s,%s,%s)",
        (name, slug, icon, order, g.admin["admin_id"]), commit=True
    )
    return jsonify({"message": "Category created", "id": new_id}), 201


@app.route("/api/admin/categories/<int:cat_id>", methods=["PUT"])
@require_auth
def admin_update_category(cat_id):
    data  = request.get_json(silent=True) or {}
    name  = (data.get("name")      or "").strip()
    icon  = (data.get("icon")      or "📋").strip()
    order = int(data.get("sort_order", 0))
    active = int(bool(data.get("is_active", True)))

    query(
        "UPDATE categories SET name=%s, icon=%s, sort_order=%s, is_active=%s WHERE id=%s",
        (name, icon, order, active, cat_id), commit=True
    )
    return jsonify({"message": "Category updated"})


@app.route("/api/admin/categories/<int:cat_id>", methods=["DELETE"])
@require_auth
def admin_delete_category(cat_id):
    query("UPDATE categories SET is_active=0 WHERE id=%s", (cat_id,), commit=True)
    return jsonify({"message": "Category deactivated"})


# ─────────────────────────────────────────────────────────────
#  ADMIN — Q&A CRUD
# ─────────────────────────────────────────────────────────────

@app.route("/api/admin/qa")
@require_auth
def admin_list_qa():
    status = request.args.get("status", "")
    cat_id = request.args.get("category_id", "")
    search = request.args.get("q", "")
    page   = max(1, int(request.args.get("page", 1)))
    per    = min(50, int(request.args.get("per_page", 20)))
    offset = (page - 1) * per

    where_clauses = ["1=1"]
    params = []

    if status in ("live", "draft"):
        where_clauses.append("qp.status=%s")
        params.append(status)
    if cat_id.isdigit():
        where_clauses.append("qp.category_id=%s")
        params.append(int(cat_id))
    if search:
        where_clauses.append("(qp.question LIKE %s OR qp.answer LIKE %s)")
        params += [f"%{search}%", f"%{search}%"]

    where = " AND ".join(where_clauses)

    total = query(
        f"SELECT COUNT(*) AS n FROM qa_pairs qp WHERE {where}",
        params, fetchone=True
    )["n"]

    rows = query(
        f"""SELECT qp.id, qp.question, qp.answer, qp.tags, qp.status,
                   qp.view_count, qp.helpful_yes, qp.helpful_no,
                   qp.sort_order, qp.created_at, qp.updated_at,
                   c.name AS category_name, c.slug AS category_slug
            FROM qa_pairs qp
            JOIN categories c ON c.id = qp.category_id
            WHERE {where}
            ORDER BY qp.category_id, qp.sort_order
            LIMIT %s OFFSET %s""",
        params + [per, offset]
    )

    return jsonify({"total": total, "page": page, "per_page": per, "data": rows})


@app.route("/api/admin/qa", methods=["POST"])
@require_auth
def admin_add_qa():
    data     = request.get_json(silent=True) or {}
    cat_id   = data.get("category_id")
    question = (data.get("question") or "").strip()
    answer   = (data.get("answer")   or "").strip()
    tags     = (data.get("tags")     or "").strip()
    status   = data.get("status", "live")
    order    = int(data.get("sort_order", 0))

    if not cat_id or not question or not answer:
        return jsonify({"error": "category_id, question, and answer are required"}), 400
    if status not in ("live", "draft"):
        return jsonify({"error": "status must be 'live' or 'draft'"}), 400

    cat = query("SELECT id FROM categories WHERE id=%s AND is_active=1",
                (cat_id,), fetchone=True)
    if not cat:
        return jsonify({"error": "Invalid category"}), 400

    new_id = query(
        """INSERT INTO qa_pairs
           (category_id, question, answer, tags, status, sort_order, created_by)
           VALUES (%s,%s,%s,%s,%s,%s,%s)""",
        (cat_id, question, answer, tags or None, status, order,
         g.admin["admin_id"]), commit=True
    )
    return jsonify({"message": "Q&A created", "id": new_id}), 201


@app.route("/api/admin/qa/<int:qa_id>", methods=["GET"])
@require_auth
def admin_get_qa(qa_id):
    row = query(
        """SELECT qp.*, c.name AS category_name
           FROM qa_pairs qp JOIN categories c ON c.id=qp.category_id
           WHERE qp.id=%s""",
        (qa_id,), fetchone=True
    )
    if not row:
        return jsonify({"error": "Not found"}), 404
    return jsonify(row)


@app.route("/api/admin/qa/<int:qa_id>", methods=["PUT"])
@require_auth
def admin_update_qa(qa_id):
    data     = request.get_json(silent=True) or {}
    cat_id   = data.get("category_id")
    question = (data.get("question") or "").strip()
    answer   = (data.get("answer")   or "").strip()
    tags     = (data.get("tags")     or "").strip()
    status   = data.get("status", "live")
    order    = int(data.get("sort_order", 0))

    if not question or not answer:
        return jsonify({"error": "question and answer are required"}), 400

    query(
        """UPDATE qa_pairs SET category_id=%s, question=%s, answer=%s,
           tags=%s, status=%s, sort_order=%s, updated_by=%s WHERE id=%s""",
        (cat_id, question, answer, tags or None, status, order,
         g.admin["admin_id"], qa_id), commit=True
    )
    return jsonify({"message": "Q&A updated"})


@app.route("/api/admin/qa/<int:qa_id>", methods=["DELETE"])
@require_auth
def admin_delete_qa(qa_id):
    query("DELETE FROM qa_pairs WHERE id=%s", (qa_id,), commit=True)
    return jsonify({"message": "Q&A deleted"})


# ─────────────────────────────────────────────────────────────
#  ADMIN — PENDING QUERIES
# ─────────────────────────────────────────────────────────────

@app.route("/api/admin/pending-queries")
@require_auth
def admin_list_pending():
    status = request.args.get("status", "new")
    page   = max(1, int(request.args.get("page", 1)))
    per    = min(50, int(request.args.get("per_page", 20)))
    offset = (page - 1) * per

    total = query(
        "SELECT COUNT(*) AS n FROM pending_queries WHERE status=%s",
        (status,), fetchone=True
    )["n"]

    rows = query(
        """SELECT pq.*, a.name AS resolved_by_name
           FROM pending_queries pq
           LEFT JOIN admins a ON a.id = pq.resolved_by
           WHERE pq.status=%s
           ORDER BY
             FIELD(pq.priority,'high','medium','low'),
             pq.submitted_at ASC
           LIMIT %s OFFSET %s""",
        (status, per, offset)
    )
    return jsonify({"total": total, "page": page, "per_page": per, "data": rows})


@app.route("/api/admin/pending-queries/<int:pq_id>/status", methods=["PATCH"])
@require_auth
def admin_update_pending_status(pq_id):
    data      = request.get_json(silent=True) or {}
    new_status = data.get("status")
    note       = (data.get("admin_note") or "").strip()
    valid      = {"in_review", "responded", "dismissed", "converted"}

    if new_status not in valid:
        return jsonify({"error": f"status must be one of {valid}"}), 400

    query(
        """UPDATE pending_queries
           SET status=%s, admin_note=%s, resolved_at=NOW(), resolved_by=%s
           WHERE id=%s""",
        (new_status, note or None, g.admin["admin_id"], pq_id), commit=True
    )
    return jsonify({"message": "Status updated"})


@app.route("/api/admin/pending-queries/<int:pq_id>/convert", methods=["POST"])
@require_auth
def admin_convert_to_qa(pq_id):
    """Convert a pending query into a live Q&A pair."""
    data     = request.get_json(silent=True) or {}
    cat_id   = data.get("category_id")
    question = (data.get("question") or "").strip()
    answer   = (data.get("answer")   or "").strip()
    tags     = (data.get("tags")     or "").strip()
    status   = data.get("status", "live")

    if not cat_id or not question or not answer:
        return jsonify({"error": "category_id, question, answer required"}), 400

    pq = query("SELECT id FROM pending_queries WHERE id=%s", (pq_id,), fetchone=True)
    if not pq:
        return jsonify({"error": "Pending query not found"}), 404

    new_qa_id = query(
        """INSERT INTO qa_pairs
           (category_id, question, answer, tags, status, created_by)
           VALUES (%s,%s,%s,%s,%s,%s)""",
        (cat_id, question, answer, tags or None, status,
         g.admin["admin_id"]), commit=True
    )

    query(
        """UPDATE pending_queries
           SET status='converted', converted_qa_id=%s,
               resolved_at=NOW(), resolved_by=%s
           WHERE id=%s""",
        (new_qa_id, g.admin["admin_id"], pq_id), commit=True
    )

    return jsonify({
        "message":  "Converted to Q&A successfully",
        "qa_id":    new_qa_id,
        "qa_status": status
    }), 201


@app.route("/api/admin/pending-queries/<int:pq_id>/priority", methods=["PATCH"])
@require_auth
def admin_update_priority(pq_id):
    data     = request.get_json(silent=True) or {}
    priority = data.get("priority")
    if priority not in ("low", "medium", "high"):
        return jsonify({"error": "priority must be low/medium/high"}), 400
    query("UPDATE pending_queries SET priority=%s WHERE id=%s",
          (priority, pq_id), commit=True)
    return jsonify({"message": "Priority updated"})


# ─────────────────────────────────────────────────────────────
#  ADMIN — ANALYTICS
# ─────────────────────────────────────────────────────────────

@app.route("/api/admin/analytics/queries-per-day")
@require_auth
def analytics_queries_per_day():
    days = min(30, int(request.args.get("days", 7)))
    rows = query(
        """SELECT DATE(viewed_at) AS date, COUNT(*) AS views
           FROM query_log
           WHERE viewed_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
           GROUP BY DATE(viewed_at)
           ORDER BY date""",
        (days,)
    )
    return jsonify(rows)


@app.route("/api/admin/analytics/top-questions")
@require_auth
def analytics_top_questions():
    limit = min(20, int(request.args.get("limit", 10)))
    rows = query(
        """SELECT q.id, q.question, q.view_count,
                  q.helpful_yes, q.helpful_no,
                  c.name AS category_name
           FROM qa_pairs q
           JOIN categories c ON c.id = q.category_id
           ORDER BY q.view_count DESC
           LIMIT %s""",
        (limit,)
    )
    return jsonify(rows)


@app.route("/api/admin/analytics/pending-summary")
@require_auth
def analytics_pending_summary():
    rows = query(
        """SELECT status, COUNT(*) AS count
           FROM pending_queries GROUP BY status"""
    )
    return jsonify(rows)


# ─────────────────────────────────────────────────────────────
#  ADMIN — USER MANAGEMENT  (super admin only)
# ─────────────────────────────────────────────────────────────

@app.route("/api/admin/users")
@require_super
def admin_list_users():
    rows = query(
        "SELECT id, name, email, role, is_active, created_at FROM admins ORDER BY created_at"
    )
    return jsonify(rows)


@app.route("/api/admin/users", methods=["POST"])
@require_super
def admin_add_user():
    data     = request.get_json(silent=True) or {}
    name     = (data.get("name")     or "").strip()
    email    = (data.get("email")    or "").strip().lower()
    password = (data.get("password") or "").encode()
    role     = data.get("role", "admin")

    if not name or not email or not password:
        return jsonify({"error": "name, email, and password required"}), 400
    if role not in ("admin", "super"):
        return jsonify({"error": "role must be admin or super"}), 400

    pw_hash = bcrypt.hashpw(password, bcrypt.gensalt()).decode()

    try:
        new_id = query(
            "INSERT INTO admins (name, email, password_hash, role) VALUES (%s,%s,%s,%s)",
            (name, email, pw_hash, role), commit=True
        )
    except mysql.connector.IntegrityError:
        return jsonify({"error": "Email already registered"}), 409

    return jsonify({"message": "Admin user created", "id": new_id}), 201


@app.route("/api/admin/users/<int:user_id>/toggle", methods=["PATCH"])
@require_super
def admin_toggle_user(user_id):
    row = query("SELECT is_active FROM admins WHERE id=%s", (user_id,), fetchone=True)
    if not row:
        return jsonify({"error": "User not found"}), 404
    new_state = 0 if row["is_active"] else 1
    query("UPDATE admins SET is_active=%s WHERE id=%s",
          (new_state, user_id), commit=True)
    return jsonify({"is_active": bool(new_state)})


# ─────────────────────────────────────────────────────────────
#  RUN
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", 5000)),
        debug=os.getenv("FLASK_DEBUG", "true").lower() == "true"
    )
