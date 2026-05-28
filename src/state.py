import csv
import io
from collections import Counter, defaultdict
from datetime import date, datetime
from typing import Iterable, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from flask import Response, request, send_file
from flask_restx import Namespace, Resource
from sqlalchemy import func

from src.config import SYDNEY_TZ, api, db
from src.helper import active_required, get_current_user_from_jwt
from src.models import ApiUsage, User

state_namespace = Namespace("state", description="API usage statistics")


def _parse_ymd(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def _apply_date_range(query, start_ymd: Optional[str], end_ymd: Optional[str]):
    start_d = _parse_ymd(start_ymd)
    end_d = _parse_ymd(end_ymd)
    if start_d:
        start_dt = datetime.combine(start_d, datetime.min.time(), tzinfo=SYDNEY_TZ)
        query = query.filter(ApiUsage.timestamp >= start_dt)
    if end_d:
        end_dt = datetime.combine(end_d, datetime.max.time(), tzinfo=SYDNEY_TZ)
        query = query.filter(ApiUsage.timestamp <= end_dt)
    return query


def _daily_counts(rows: Iterable[ApiUsage]) -> list[tuple[str, int]]:
    counts: dict[str, int] = defaultdict(int)
    for r in rows:
        ts = r.timestamp
        if isinstance(ts, datetime):
            try:
                ts = ts.astimezone(SYDNEY_TZ)
            except Exception:
                pass
            day = ts.date().isoformat()
        else:
            day = str(ts)[:10]
        counts[day] += 1
    return sorted(counts.items(), key=lambda x: x[0])


def _endpoint_counts(rows: Iterable[ApiUsage], top_n: int = 10) -> list[tuple[str, int]]:
    c = Counter(f"{r.method} {r.endpoint}" for r in rows)
    return c.most_common(top_n)


def _csv_response(filename: str, header: list[str], rows: list[list]):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(header)
    writer.writerows(rows)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _png_response(title: str, daily: list[tuple[str, int]]):
    x = [d for d, _ in daily]
    y = [c for _, c in daily]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(x, y, marker="o", linewidth=2)
    ax.set_title(title)
    ax.set_xlabel("Date (Sydney)")
    ax.set_ylabel("Requests")
    ax.grid(True, alpha=0.3)
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()

    bio = io.BytesIO()
    fig.savefig(bio, format="png", dpi=150)
    plt.close(fig)
    bio.seek(0)
    return send_file(bio, mimetype="image/png", as_attachment=False)


def _resolve_scope():
    """
    Scope rules:
    - default: current user's usage
    - user_id=<id>: admin-only unless id == current user
    - aggregate=1: admin-only; excludes admin activity
    """
    current_user = get_current_user_from_jwt()

    aggregate = request.args.get("aggregate")
    aggregate_on = str(aggregate).strip().lower() in {"1", "true", "yes"}

    user_id = request.args.get("user_id", type=int)
    if aggregate_on:
        if current_user.role != "admin":
            api.abort(403, "Admin access required")
        q = ApiUsage.query.join(User, User.id == ApiUsage.user_id).filter(func.lower(User.role) != "admin")
        title = "Daily API usage (all users, excluding admin)"
        filename_prefix = "aggregate"
        return current_user, q, title, filename_prefix

    if user_id is not None and user_id != current_user.id:
        if current_user.role != "admin":
            api.abort(403, "Admin access required")
        target = db.session.get(User, user_id)
        if not target:
            api.abort(404, "User not found")
        q = ApiUsage.query.filter(ApiUsage.user_id == user_id)
        title = f"Daily API usage for user {target.username}"
        filename_prefix = f"user_{user_id}"
        return current_user, q, title, filename_prefix

    # self
    q = ApiUsage.query.filter(ApiUsage.user_id == current_user.id)
    title = f"Daily API usage for {current_user.username}"
    filename_prefix = "my"
    return current_user, q, title, filename_prefix


@state_namespace.route("/usage/csv")
class UsageCSV(Resource):
    @state_namespace.doc(
        summary="Usage statistics as CSV",
        description="All active accounts. Download usage stats as CSV. "
        "Optional: user_id=<id> (admin-only) or aggregate=1 (admin-only, excludes admin).",
    )
    @state_namespace.param("start_date", "YYYY-MM-DD (Sydney)", required=False)
    @state_namespace.param("end_date", "YYYY-MM-DD (Sydney)", required=False)
    @state_namespace.param("user_id", "Admin-only: target user id", required=False)
    @state_namespace.param("aggregate", "Admin-only: 1 to aggregate all users (excluding admin)", required=False)
    @active_required
    def get(self):
        _, q, _, filename_prefix = _resolve_scope()
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        q = q.order_by(ApiUsage.timestamp.asc())
        q = _apply_date_range(q, start_date, end_date)
        rows = q.all()

        daily = _daily_counts(rows)
        endpoints = _endpoint_counts(rows, top_n=20)

        out_rows: list[list] = []
        for d, c in daily:
            out_rows.append(["daily", d, "", c])
        for ep, c in endpoints:
            out_rows.append(["endpoint_top", "", ep, c])

        return _csv_response(
            f"{filename_prefix}_usage.csv",
            ["type", "date", "endpoint", "requests"],
            out_rows,
        )


@state_namespace.route("/usage/png")
class UsagePNG(Resource):
    @state_namespace.doc(
        summary="Usage statistics as PNG chart",
        description="All active accounts. View usage stats as a PNG chart. "
        "Optional: user_id=<id> (admin-only) or aggregate=1 (admin-only, excludes admin).",
    )
    @state_namespace.param("start_date", "YYYY-MM-DD (Sydney)", required=False)
    @state_namespace.param("end_date", "YYYY-MM-DD (Sydney)", required=False)
    @state_namespace.param("user_id", "Admin-only: target user id", required=False)
    @state_namespace.param("aggregate", "Admin-only: 1 to aggregate all users (excluding admin)", required=False)
    @active_required
    def get(self):
        _, q, title, _ = _resolve_scope()
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        q = q.order_by(ApiUsage.timestamp.asc())
        q = _apply_date_range(q, start_date, end_date)
        rows = q.all()
        daily = _daily_counts(rows)
        return _png_response(title, daily)