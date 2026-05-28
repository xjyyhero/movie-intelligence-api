from flask import request, jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from src.models import ApiUsage
from src.config import db,app,SYDNEY_TZ
from datetime import datetime

@app.after_request
def log_api_usage(response):

    try:
        verify_jwt_in_request(optional=True)
        user_id = get_jwt_identity()
        if user_id:
            api_usage = ApiUsage(
                user_id=int(user_id),
                endpoint=request.path,
                method=request.method,
                status_code=response.status_code,
                timestamp=datetime.now(SYDNEY_TZ),
            )
            db.session.add(api_usage)
            db.session.commit()
    except Exception:
        pass
    return response