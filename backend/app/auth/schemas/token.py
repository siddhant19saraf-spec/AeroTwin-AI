"""
AeroTwin AI — Authentication Schemas

Pydantic models for authentication request/response validation.
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class TokenResponse(BaseModel):
    """Response schema returned after successful authentication."""

    access_token: str = Field(..., description="JWT access token for API authorization")
    refresh_token: str = Field(..., description="JWT refresh token for token renewal")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Access token TTL in seconds")


class TokenRefreshRequest(BaseModel):
    """Request schema for refreshing an expired access token."""

    refresh_token: str = Field(..., description="Valid refresh token", min_length=1)


class TokenRefreshResponse(BaseModel):
    """Response schema for token refresh."""

    access_token: str = Field(..., description="New JWT access token")
    refresh_token: str | None = Field(default=None, description="New refresh token (if rotated)")
    token_type: str = Field(default="bearer")
    expires_in: int = Field(..., description="Access token TTL in seconds")


class LoginRequest(BaseModel):
    """Request schema for email/password login."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., description="User password", min_length=1)


class LoginResponse(BaseModel):
    """Response schema for successful login."""

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer")
    expires_in: int = Field(..., description="Access token TTL in seconds")
    user: dict = Field(..., description="Authenticated user profile")


class UserCreateRequest(BaseModel):
    """Request schema for user registration."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(
        ...,
        description="User password (min 12 characters)",
        min_length=12,
        max_length=128,
    )
    display_name: str = Field(
        ...,
        description="User display name",
        min_length=1,
        max_length=255,
    )


class ChangePasswordRequest(BaseModel):
    """Request schema for password change."""

    current_password: str = Field(..., description="Current password")
    new_password: str = Field(
        ...,
        description="New password (min 12 characters)",
        min_length=12,
        max_length=128,
    )


class EmailVerificationRequest(BaseModel):
    """Request schema for email verification."""

    email: str = Field(..., description="Email address to verify")
    token: str = Field(..., description="Email verification token")


class PasswordResetRequest(BaseModel):
    """Request schema for requesting a password reset."""

    email: EmailStr = Field(..., description="Email address for the account")


class PasswordResetConfirm(BaseModel):
    """Request schema for completing a password reset."""

    token: str = Field(..., description="Password reset token")
    new_password: str = Field(
        ...,
        description="New password (min 12 characters)",
        min_length=12,
        max_length=128,
    )


class MFASetupResponse(BaseModel):
    """Response schema for MFA setup."""

    secret: str = Field(..., description="TOTP shared secret")
    qr_code_url: str = Field(..., description="URL for QR code (otpauth://)")


class MFAVerifyRequest(BaseModel):
    """Request schema for verifying an MFA code."""

    code: str = Field(..., description="TOTP verification code", min_length=6, max_length=6)


class LoginHistoryItem(BaseModel):
    """Schema for a single login history entry."""

    timestamp: datetime = Field(..., description="When the login occurred")
    ip_address: str | None = Field(default=None, description="IP address of the request")
    user_agent: str | None = Field(default=None, description="User agent string")
    success: bool = Field(..., description="Whether the login was successful")


class AccountLockoutInfo(BaseModel):
    """Schema for account lockout status."""

    is_locked: bool = Field(..., description="Whether the account is currently locked")
    locked_until: datetime | None = Field(default=None, description="When the lock expires")
    remaining_attempts: int = Field(..., description="Remaining login attempts before lockout")


class OAuthIdTokenRequest(BaseModel):
    """Request schema for Google Sign-In via a verified ID token."""

    id_token: str = Field(..., description="Google-issued OIDC ID token (JWT)")
    redirect_uri: str | None = Field(
        default=None, description="OAuth redirect URI (used to validate the token's intended audience)"
    )


class OAuthCodeRequest(BaseModel):
    """Request schema for completing the Google authorization-code flow."""

    code: str = Field(..., description="Authorization code from the Google redirect")
    redirect_uri: str = Field(..., description="Exact redirect URI used in the authorization request")
    state: str = Field(..., description="CSRF state value returned by the redirect")


class OAuthAuthorizeResponse(BaseModel):
    """Response schema for the Google authorization URL."""

    authorization_url: str = Field(..., description="URL the frontend should redirect to")
    state: str = Field(..., description="CSRF state value to verify on callback")
    nonce: str = Field(..., description="Replay-protection nonce")
