from fastapi import APIRouter, Depends, Response

from app.services.auth import get_current_user
from app.controllers.data_controller import get_data


router = APIRouter(prefix="/api", tags=["Data"])


@router.get("/data")
async def read_data(
    response: Response,
    current_user: dict = Depends(get_current_user)
):
    return await get_data(current_user, response)



from fastapi import APIRouter, Depends, Response

from app.services.auth import get_current_user
from app.controllers.data_controller import get_data, get_status

router = APIRouter(prefix="/api", tags=["Data"])


@router.get("/data")
async def read_data(
    response: Response,
    current_user: dict = Depends(get_current_user)
):
    # Fetch data after checking rate limit
    return await get_data(current_user, response)


@router.get("/status")
async def read_status(
    current_user: dict = Depends(get_current_user)
):
    # Fetch user's rate limit configuration
    return await get_status(current_user)
