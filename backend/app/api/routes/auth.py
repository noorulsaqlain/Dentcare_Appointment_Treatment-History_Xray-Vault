from fastapi import APIRouter, Depends, Request, status
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import get_current_user
from app.schemas.user import UserRegisterSchema, UserLoginSchema, UpdateDetailsSchema, UpdatePasswordSchema
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    data: UserRegisterSchema,
    request: Request,
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return await auth_service.register_user(db, data, ip_address, user_agent)


@router.post("/login", status_code=status.HTTP_200_OK)
async def login(
    data: UserLoginSchema,
    request: Request,
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return await auth_service.login_user(db, data, ip_address, user_agent)


@router.get("/me", status_code=status.HTTP_200_OK)
async def get_me(
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    return await auth_service.get_user_profile(db, current_user["id"])


@router.put("/profile", status_code=status.HTTP_200_OK)
@router.put("/updatedetails", status_code=status.HTTP_200_OK, include_in_schema=False)
async def update_profile(
    data: UpdateDetailsSchema,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    return await auth_service.update_user_details(db, current_user["id"], data)


@router.put("/updatepassword", status_code=status.HTTP_200_OK)
async def update_password(
    data: UpdatePasswordSchema,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    return await auth_service.update_user_password(db, current_user["id"], data)
