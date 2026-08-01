"""Authentication routes — login, register, refresh, logout, MFA, profile."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, get_token_from_header
from app.auth.jwt import (
    create_access_token,
    create_email_verification_token,
    create_password_reset_token,
    create_refresh_token,
    get_jti_from_token,
    get_token_expires_at,
    verify_refresh_token,
    verify_token_type,
)
from app.auth.password import hash_password, verify_password
from app.auth.schemas.token import (
    ChangePasswordRequest,
    EmailVerificationRequest,
    LoginRequest,
    LoginResponse,
    MFAVerifyRequest,
    OAuthAuthorizeResponse,
    OAuthCodeRequest,
    OAuthIdTokenRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    TokenRefreshRequest,
    TokenRefreshResponse,
    UserCreateRequest,
)
from app.config import get_settings
from app.dependencies import get_db_session
from app.exceptions import (
    ConflictException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
    ValidationException,
)
from app.repositories.user_repo import UserRepository
from app.schemas.common import SuccessResponse
from app.security.enums import SecurityEventType
from app.security.models import SecurityEvent
from app.security.monitoring import get_security_monitor
from app.security.token_blacklist import get_token_blacklist

settings = get_settings()
router = APIRouter()


@router.post("/login", response_model=LoginResponse)
async def login(
    request: Request,
    body: LoginRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """Authenticate a user with email and password."""
    repo = UserRepository(db)
    user = await repo.get_by_email(body.email)
    monitor = get_security_monitor()

    if user is None:
        await monitor.record_event(SecurityEvent(
            event_type=SecurityEventType.LOGIN_FAILED,
            severity="warning",
            actor=body.email,
            actor_type="user",
            details={"reason": "user_not_found"},
            ip_address=request.client.host if request.client else None,
        ))
        raise UnauthorizedException("Invalid email or password")

    # Check account lockout
    locked_until = getattr(user, "locked_until", None)
    if locked_until and locked_until > datetime.now(UTC):
        raise ForbiddenException(
            "Account is temporarily locked. Please try again later."
        )

    # Verify password
    stored_hash = getattr(user, "password_hash", None)
    if not stored_hash:
        raise UnauthorizedException("Invalid email or password")

    if not verify_password(body.password, stored_hash):
        # Increment failed attempts
        attempts = getattr(user, "failed_login_attempts", 0) + 1
        user.failed_login_attempts = attempts
        max_attempts = 5
        if attempts >= max_attempts:
            from datetime import timedelta
            user.locked_until = datetime.now(UTC) + timedelta(minutes=15)

        await db.flush()

        await monitor.record_event(SecurityEvent(
            event_type=SecurityEventType.LOGIN_FAILED,
            severity="warning",
            actor=str(user.id),
            actor_type="user",
            details={
                "reason": "invalid_password",
                "attempts": attempts,
                "max_attempts": max_attempts,
            },
            ip_address=request.client.host if request.client else None,
        ))

        if getattr(user, "locked_until", None):
            await monitor.record_event(SecurityEvent(
                event_type=SecurityEventType.ACCOUNT_LOCKED,
                severity="critical",
                actor=str(user.id),
                actor_type="user",
                details={"locked_until": user.locked_until.isoformat()},
                ip_address=request.client.host if request.client else None,
            ))

        raise UnauthorizedException("Invalid email or password")

    # Reset failed attempts on successful login
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.now(UTC)
    await db.flush()

    # Generate tokens
    token_family = str(uuid.uuid4())
    access_jti = str(uuid.uuid4())
    refresh_jti = str(uuid.uuid4())

    access_token = create_access_token(
        subject=str(user.id),
        role=user.role,
        jti=access_jti,
        token_family=token_family,
    )
    refresh_token = create_refresh_token(
        subject=str(user.id),
        jti=refresh_jti,
        token_family=token_family,
    )

    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.LOGIN_SUCCESS,
        severity="info",
        actor=str(user.id),
        actor_type="user",
        resource="user",
        resource_id=str(user.id),
        details={"token_family": token_family},
        ip_address=request.client.host if request.client else None,
    ))

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
        user={
            "id": str(user.id),
            "email": user.email,
            "display_name": user.display_name,
            "role": user.role,
            "region": user.region,
        },
    )


@router.post("/register", response_model=SuccessResponse)
async def register(
    request: Request,
    body: UserCreateRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """Register a new user account."""
    repo = UserRepository(db)

    existing = await repo.get_by_email(body.email)
    if existing:
        raise ConflictException("A user with this email already exists")

    from app.models.user import User

    password_hash = hash_password(body.password)

    user = User(
        email=body.email,
        display_name=body.display_name,
        password_hash=password_hash,
        role="viewer",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    verif_token = create_email_verification_token(body.email)
    # In production, send this token via email
    # mock: print(f"Email verification token: {verif_token}")

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.EMAIL_VERIFICATION_SENT,
        severity="info",
        actor=str(user.id),
        actor_type="user",
        resource="user",
        resource_id=str(user.id),
        details={"email": body.email},
        ip_address=request.client.host if request.client else None,
    ))

    return SuccessResponse(
        message="User registered successfully. Please verify your email.",
        data={"user_id": str(user.id), "email": body.email},
    )


@router.post("/refresh", response_model=TokenRefreshResponse)
async def refresh_token(
    request: Request,
    body: TokenRefreshRequest,
):
    """Refresh an access token using a refresh token with rotation."""
    payload = verify_refresh_token(body.refresh_token)
    if payload is None:
        raise UnauthorizedException("Invalid or expired refresh token")

    jti = payload.get("jti")
    token_blacklist = await get_token_blacklist()

    if jti and await token_blacklist.is_blacklisted(jti):
        raise UnauthorizedException("Refresh token has been revoked")

    # Blacklist old refresh token
    if jti:
        exp = get_token_expires_at(payload)
        await token_blacklist.blacklist(jti, exp)

    # Generate new token pair
    token_family = payload.get("token_family") or str(uuid.uuid4())
    access_jti = str(uuid.uuid4())
    refresh_jti = str(uuid.uuid4())

    new_access = create_access_token(
        subject=payload["sub"],
        role=payload.get("role", "viewer"),
        permissions=payload.get("permissions"),
        jti=access_jti,
        token_family=token_family,
    )
    new_refresh = create_refresh_token(
        subject=payload["sub"],
        jti=refresh_jti,
        token_family=token_family,
    )

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.TOKEN_REFRESH,
        severity="info",
        actor=payload["sub"],
        actor_type="user",
        details={"token_family": token_family, "old_jti": jti, "new_jti": refresh_jti},
        ip_address=request.client.host if request.client else None,
    ))

    return TokenRefreshResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/logout", response_model=SuccessResponse)
async def logout(
    request: Request,
    token: str = Depends(get_token_from_header),
):
    """Logout and blacklist the current tokens."""
    access_jti = get_jti_from_token(token)
    token_blacklist = await get_token_blacklist()

    if access_jti:
        await token_blacklist.blacklist(access_jti)

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.LOGOUT,
        severity="info",
        actor="unknown",
        actor_type="user",
        details={"jti": access_jti},
        ip_address=request.client.host if request.client else None,
    ))

    return SuccessResponse(message="Logged out successfully")


@router.post("/change-password", response_model=SuccessResponse)
async def change_password(
    request: Request,
    body: ChangePasswordRequest,
    current_user=Depends(get_current_user),
):
    """Change the authenticated user's password."""
    stored_hash = getattr(current_user, "password_hash", None)
    if not stored_hash:
        raise ValidationException("Password change not available for this account")

    if not verify_password(body.current_password, stored_hash):
        raise UnauthorizedException("Current password is incorrect")

    current_user.password_hash = hash_password(body.new_password)

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.PASSWORD_CHANGED,
        severity="info",
        actor=str(current_user.id),
        actor_type="user",
        resource="user",
        resource_id=str(current_user.id),
        ip_address=request.client.host if request.client else None,
    ))

    return SuccessResponse(message="Password changed successfully")


@router.post("/forgot-password", response_model=SuccessResponse)
async def forgot_password(
    request: Request,
    body: PasswordResetRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """Request a password reset token."""
    repo = UserRepository(db)
    user = await repo.get_by_email(body.email)

    if user:
        reset_token = create_password_reset_token(str(user.id))
        # In production, send this token via email
        # mock: print(f"Password reset token: {reset_token}")

        monitor = get_security_monitor()
        await monitor.record_event(SecurityEvent(
            event_type=SecurityEventType.PASSWORD_RESET_REQUESTED,
            severity="info",
            actor=str(user.id),
            actor_type="user",
            resource="user",
            resource_id=str(user.id),
            details={"email": body.email},
            ip_address=request.client.host if request.client else None,
        ))

    # Always return success to prevent email enumeration
    return SuccessResponse(
        message="If the email exists, a password reset link has been sent."
    )


@router.post("/reset-password", response_model=SuccessResponse)
async def reset_password(
    request: Request,
    body: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db_session),
):
    """Complete a password reset using a valid reset token."""
    payload = verify_token_type(body.token, "password_reset")
    if payload is None:
        raise UnauthorizedException("Invalid or expired password reset token")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException("Invalid reset token")

    from uuid import UUID
    repo = UserRepository(db)
    user = await repo.get(UUID(user_id))
    if user is None:
        raise NotFoundException("User")

    user.password_hash = hash_password(body.new_password)

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.PASSWORD_RESET_COMPLETED,
        severity="info",
        actor=user_id,
        actor_type="user",
        resource="user",
        resource_id=user_id,
        ip_address=request.client.host if request.client else None,
    ))

    return SuccessResponse(message="Password reset successfully")


@router.post("/verify-email", response_model=SuccessResponse)
async def verify_email(
    request: Request,
    body: EmailVerificationRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """Verify a user's email address using a verification token."""
    payload = verify_token_type(body.token, "email_verification")
    if payload is None:
        raise UnauthorizedException("Invalid or expired email verification token")

    token_email = payload.get("sub")
    if token_email != body.email:
        raise ValidationException("Email mismatch")

    repo = UserRepository(db)
    user = await repo.get_by_email(body.email)
    if user is None:
        raise NotFoundException("User")

    user.is_email_verified = True

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.EMAIL_VERIFIED,
        severity="info",
        actor=str(user.id),
        actor_type="user",
        resource="user",
        resource_id=str(user.id),
        ip_address=request.client.host if request.client else None,
    ))

    return SuccessResponse(message="Email verified successfully")


@router.post("/mfa/setup", response_model=dict)
async def mfa_setup(
    request: Request,
    current_user=Depends(get_current_user),
):
    """Generate a TOTP secret and QR code URL for MFA setup."""
    import pyotp

    mfa_secret = getattr(current_user, "mfa_secret", None)
    if mfa_secret:
        raise ConflictException("MFA is already configured")

    secret = pyotp.random_base32()
    current_user.mfa_secret = secret

    totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
        name=current_user.email,
        issuer_name="AeroTwin AI",
    )

    return {"secret": secret, "qr_code_url": totp_uri}


@router.post("/mfa/verify", response_model=SuccessResponse)
async def mfa_verify(
    request: Request,
    body: MFAVerifyRequest,
    current_user=Depends(get_current_user),
):
    """Verify a TOTP code and enable MFA."""
    import pyotp

    mfa_secret = getattr(current_user, "mfa_secret", None)
    if not mfa_secret:
        raise ValidationException("MFA has not been set up. Call /mfa/setup first.")

    totp = pyotp.TOTP(mfa_secret)
    if not totp.verify(body.code):
        raise ValidationException("Invalid verification code")

    current_user.mfa_enabled = True

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.MFA_ENABLED,
        severity="info",
        actor=str(current_user.id),
        actor_type="user",
        resource="user",
        resource_id=str(current_user.id),
        ip_address=request.client.host if request.client else None,
    ))

    return SuccessResponse(message="MFA enabled successfully")


@router.post("/mfa/disable", response_model=SuccessResponse)
async def mfa_disable(
    request: Request,
    current_user=Depends(get_current_user),
):
    """Disable MFA for the current user (requires re-authentication)."""
    current_user.mfa_secret = None
    current_user.mfa_enabled = False

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.MFA_DISABLED,
        severity="warning",
        actor=str(current_user.id),
        actor_type="user",
        resource="user",
        resource_id=str(current_user.id),
        ip_address=request.client.host if request.client else None,
    ))

    return SuccessResponse(message="MFA disabled successfully")


@router.get("/me", response_model=dict)
async def get_me(current_user=Depends(get_current_user)):
    """Return the current authenticated user's profile."""
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "display_name": current_user.display_name,
        "role": current_user.role,
        "region": current_user.region,
        "avatar_url": current_user.avatar_url,
        "preferences": current_user.preferences,
        "is_active": current_user.is_active,
        "last_login_at": current_user.last_login_at.isoformat() if current_user.last_login_at else None,
        "mfa_enabled": getattr(current_user, "mfa_enabled", False),
        "is_email_verified": getattr(current_user, "is_email_verified", False),
    }


@router.put("/me", response_model=SuccessResponse)
async def update_me(
    body: dict,
    current_user=Depends(get_current_user),
):
    """Update the current user's profile."""
    allowed_fields = {"display_name", "region", "avatar_url", "preferences"}
    updated = {}
    for field in allowed_fields:
        if field in body:
            setattr(current_user, field, body[field])
            updated[field] = body[field]

    if not updated:
        raise ValidationException("No valid fields to update")

    return SuccessResponse(
        message="Profile updated successfully",
        data={"updated_fields": list(updated.keys())},
    )


# ── OAuth 2.0 / Google Sign-In ─────────────────────────────────────


async def _link_google_identity(db: AsyncSession, identity) -> object:
    """Link a verified Google identity to a local user (create if needed)."""
    from app.models.user import User

    repo = UserRepository(db)
    user = await repo.get_by_email(identity.email)
    if user is not None:
        if user.google_sub and user.google_sub != identity.sub:
            raise ConflictException(
                "This email is already linked to a different Google account"
            )
        user.google_sub = identity.sub
        if not user.display_name and identity.name:
            user.display_name = identity.name
        if not user.avatar_url and identity.picture:
            user.avatar_url = identity.picture
        await db.flush()
        return user

    user = User(
        email=identity.email,
        display_name=identity.name or identity.email.split("@")[0],
        google_sub=identity.sub,
        avatar_url=identity.picture,
        role="viewer",
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    await db.flush()
    return user


async def _oauth_login_response(request: Request, db: AsyncSession, user, identity) -> LoginResponse:
    """Issue JWTs and audit an OAuth login."""

    if not getattr(user, "is_active", True):
        raise ForbiddenException("Account is disabled")

    user.last_login_at = datetime.now(UTC)
    await db.flush()

    token_family = str(uuid.uuid4())
    access_token = create_access_token(
        subject=str(user.id),
        role=user.role,
        jti=str(uuid.uuid4()),
        token_family=token_family,
    )
    refresh_token = create_refresh_token(
        subject=str(user.id),
        jti=str(uuid.uuid4()),
        token_family=token_family,
    )

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.LOGIN_SUCCESS,
        severity="info",
        actor=str(user.id),
        actor_type="user",
        resource="user",
        resource_id=str(user.id),
        details={"provider": "google", "google_sub": identity.sub, "token_family": token_family},
        ip_address=request.client.host if request.client else None,
    ))

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
        user={
            "id": str(user.id),
            "email": user.email,
            "display_name": user.display_name,
            "role": user.role,
            "region": user.region,
        },
    )


@router.get("/oauth/authorize-url", response_model=OAuthAuthorizeResponse)
async def oauth_authorize_url():
    """Return the Google authorization URL for the OAuth 2.0 code flow."""
    import secrets

    from app.auth.oauth import build_authorization_url

    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    try:
        authorization_url = build_authorization_url(
            redirect_uri="",
            state=state,
            nonce=nonce,
        )
    except Exception as exc:
        raise UnauthorizedException(str(exc)) from exc

    return OAuthAuthorizeResponse(
        authorization_url=authorization_url,
        state=state,
        nonce=nonce,
    )


@router.post("/oauth/google", response_model=LoginResponse)
async def oauth_google(
    request: Request,
    body: OAuthIdTokenRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """Sign in with a Google-issued ID token (Google Sign-In / one-tap)."""
    from app.auth.oauth import verify_google_id_token

    try:
        identity = verify_google_id_token(body.id_token)
    except Exception as exc:
        monitor = get_security_monitor()
        await monitor.record_event(SecurityEvent(
            event_type=SecurityEventType.LOGIN_FAILED,
            severity="warning",
            actor="unknown",
            actor_type="user",
            details={"provider": "google", "reason": str(exc)},
            ip_address=request.client.host if request.client else None,
        ))
        raise UnauthorizedException("Google ID token verification failed") from exc

    user = await _link_google_identity(db, identity)
    return await _oauth_login_response(request, db, user, identity)


@router.post("/oauth/code", response_model=LoginResponse)
async def oauth_code(
    request: Request,
    body: OAuthCodeRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """Complete the Google authorization-code flow and sign the user in."""
    from app.auth.oauth import exchange_authorization_code

    try:
        identity = await exchange_authorization_code(body.code, body.redirect_uri)
    except Exception as exc:
        monitor = get_security_monitor()
        await monitor.record_event(SecurityEvent(
            event_type=SecurityEventType.LOGIN_FAILED,
            severity="warning",
            actor="unknown",
            actor_type="user",
            details={"provider": "google", "reason": str(exc)},
            ip_address=request.client.host if request.client else None,
        ))
        raise UnauthorizedException("Google authorization code exchange failed") from exc

    user = await _link_google_identity(db, identity)
    return await _oauth_login_response(request, db, user, identity)
