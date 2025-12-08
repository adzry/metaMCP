"""
Simple token‑based authentication for FastAPI.

Clients must include an ``Authorization`` header with a bearer token.
The expected token value is configured via the ``AUTH_TOKEN`` environment
variable.  If unset, authentication is disabled.
"""

import os
from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

_bearer = HTTPBearer(auto_error=False)

def get_current_token(credentials: HTTPAuthorizationCredentials = Depends(_bearer)) -> str:
    expected = os.getenv("AUTH_TOKEN")
    if not expected:
        # Authentication disabled – return dummy token
        return ""
    if credentials is None or credentials.scheme.lower() != "bearer" or credentials.credentials != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing authentication token")
    return credentials.credentials
