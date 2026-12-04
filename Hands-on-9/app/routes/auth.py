from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user, unauthorized
from app.db.database import get_session
from app.db.models import UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(
    credentials: LoginRequest, request: Request, response: Response,
    session: Session = Depends(get_session, scope="function"),
) -> TokenResponse:
    user = session.scalar(select(UserRow).where(UserRow.username == credentials.username))
    valid = verify_password(credentials.password, user.hashed_password if user else None)
    if not valid or user is None or not user.is_active:
        raise unauthorized()
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=create_access_token(user.username, request.app.state.settings))


@router.get("/me", response_model=UserResponse)
def profile(response: Response, user: UserRow = Depends(get_current_user)) -> UserRow:
    response.headers["Cache-Control"] = "no-store"
    return user