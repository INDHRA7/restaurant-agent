from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database.session import get_db
from backend.app.models.branch import Branch
from backend.app.models.user import User
from backend.app.core.authorization import require_roles
from backend.app.schemas.branch import BranchCreate, BranchUpdate 

router = APIRouter(
    prefix="/branches",
    tags=["Branch Management"]
)


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_branch(
    branch_data: BranchCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER"))
):
    new_branch = Branch(
        branch_name=branch_data.branch_name,
        address=branch_data.address,
        city=branch_data.city
    )

    db.add(new_branch)
    db.commit()
    db.refresh(new_branch)

    return {
        "message": "Branch created successfully",
        "branch": {
            "id": new_branch.id,
            "branch_name": new_branch.branch_name,
            "address": new_branch.address,
            "city": new_branch.city,
            "is_active": new_branch.is_active
        }
    }
@router.get("/")
def get_branches(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER", "MANAGER"))
):
    query = db.query(Branch).filter(
        Branch.is_active == True
    )

    if current_user.role == "MANAGER":
        query = query.filter(
            Branch.id == current_user.branch_id
        )

    branches = query.all()

    return {
        "total_branches": len(branches),
        "branches": [
            {
                "id": branch.id,
                "branch_name": branch.branch_name,
                "address": branch.address,
                "city": branch.city,
                "is_active": branch.is_active
            }
            for branch in branches
        ]
    }

@router.patch("/{branch_id}")
def update_branch(
    branch_id: int,
    branch_data: BranchUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER"))
):
    branch = db.query(Branch).filter(
        Branch.id == branch_id
    ).first()

    if branch is None:
        raise HTTPException(
            status_code=404,
            detail="Branch not found"
        )

    update_data = branch_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(branch, field, value)

    db.commit()
    db.refresh(branch)

    return {
        "message": "Branch updated successfully",
        "branch": {
            "id": branch.id,
            "branch_name": branch.branch_name,
            "address": branch.address,
            "city": branch.city,
            "is_active": branch.is_active
        }
    }
@router.patch("/{branch_id}/deactivate")
def deactivate_branch(
    branch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER"))
):
    branch = db.query(Branch).filter(
        Branch.id == branch_id
    ).first()

    if branch is None:
        raise HTTPException(
            status_code=404,
            detail="Branch not found"
        )

    branch.is_active = False

    db.commit()
    db.refresh(branch)

    return {
        "message": "Branch deactivated successfully",
        "branch_id": branch.id,
        "is_active": branch.is_active
    }
@router.patch("/{branch_id}/activate")
def activate_branch(
    branch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER"))
):
    branch = db.query(Branch).filter(
        Branch.id == branch_id
    ).first()

    if branch is None:
        raise HTTPException(
            status_code=404,
            detail="Branch not found"
        )

    branch.is_active = True

    db.commit()
    db.refresh(branch)

    return {
        "message": "Branch activated successfully",
        "branch_id": branch.id,
        "is_active": branch.is_active
    }

@router.get("/{branch_id}")
def get_branch_by_id(
    branch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER", "MANAGER"))
):
    branch = db.query(Branch).filter(
        Branch.id == branch_id,
        Branch.is_active == True
    ).first()

    if branch is None:
        raise HTTPException(
            status_code=404,
            detail="Branch not found or inactive"
        )

    if (
        current_user.role == "MANAGER"
        and current_user.branch_id != branch_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this branch"
        )

    return {
        "id": branch.id,
        "branch_name": branch.branch_name,
        "address": branch.address,
        "city": branch.city,
        "is_active": branch.is_active
    }