
from fastapi import Depends, HTTPException, status

from backend.app.core.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.models.branch import Branch
from sqlalchemy.orm import Session

def require_roles(*allowed_roles: str):

    def role_checker(
        current_user: User = Depends(get_current_user)
        
    ):

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource"
            )

        return current_user

    return role_checker

def check_branch_access(
    current_user: User,
    requested_branch_id: int,
    db: Session
):
    branch = db.query(Branch).filter(
        Branch.id == requested_branch_id,
        Branch.is_active == True
    ).first()

    if branch is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Branch not found or inactive"
        )

    if current_user.role == "OWNER":
        return True

    if (
        current_user.role == "MANAGER"
        and current_user.branch_id == requested_branch_id
    ):
        return True

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have access to this branch"
    )