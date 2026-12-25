
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# User Registration
class UserRegister(BaseModel):

    full_name: str = Field(
        min_length=2,
        max_length=100
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=72
    )

    role: str = "customer"


# User Login
class UserLogin(BaseModel):

    email: EmailStr
    password: str


# JWT Token Response
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# User Profile Response
class UserResponse(BaseModel):

    id: str
    full_name: str
    email: EmailStr
    role: str
    is_active: bool

    model_config = ConfigDict(
        from_attributes=True
    )
