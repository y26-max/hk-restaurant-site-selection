from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.auth import require_user
from app.models import User, Favorite, Shop, SearchHistory
from app.schemas import (
    UserOut, UserProfileUpdate, FavoriteCreate, FavoriteOut,
    SearchHistoryCreate, SearchHistoryOut
)

router = APIRouter(prefix="/api/users", tags=["User"])


@router.get("/profile", response_model=UserOut)
def get_profile(current_user: User = Depends(require_user)):
    return current_user


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    if payload.email:
        current_user.email = payload.email
    if payload.full_name is not None:
        current_user.full_name = payload.full_name
    if payload.phone is not None:
        current_user.phone = payload.phone
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/favorites", response_model=List[FavoriteOut])
def list_favorites(current_user: User = Depends(require_user), db: Session = Depends(get_db)):
    return db.query(Favorite).filter(Favorite.user_id == current_user.id).all()


@router.post("/favorites", response_model=FavoriteOut)
def add_favorite(
    payload: FavoriteCreate,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    shop = db.query(Shop).filter(Shop.id == payload.shop_id).first()
    if not shop:
        raise HTTPException(status_code=404, detail="Premises not found.")
    existing = db.query(Favorite).filter(
        Favorite.user_id == current_user.id,
        Favorite.shop_id == payload.shop_id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="This property is already saved.")

    fav = Favorite(user_id=current_user.id, shop_id=payload.shop_id, note=payload.note or "")
    db.add(fav)
    db.commit()
    db.refresh(fav)
    return fav


@router.delete("/favorites/{favorite_id}")
def remove_favorite(
    favorite_id: int,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    fav = db.query(Favorite).filter(
        Favorite.id == favorite_id,
        Favorite.user_id == current_user.id,
    ).first()
    if not fav:
        raise HTTPException(status_code=404, detail="Saved property not found.")
    db.delete(fav)
    db.commit()
    return {"message": "Removed from saved premises."}


@router.get("/search-history", response_model=List[SearchHistoryOut])
def list_search_history(
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    return db.query(SearchHistory).filter(
        SearchHistory.user_id == current_user.id
    ).order_by(SearchHistory.created_at.desc()).limit(50).all()


@router.post("/search-history", response_model=SearchHistoryOut)
def add_search_history(
    payload: SearchHistoryCreate,
    current_user: Optional[User] = Depends(require_user),
    db: Session = Depends(get_db),
):
    item = SearchHistory(
        user_id=current_user.id if current_user else None,
        query=payload.query or "",
        filters=payload.filters or {},
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/search-history")
def clear_search_history(
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    db.query(SearchHistory).filter(SearchHistory.user_id == current_user.id).delete()
    db.commit()
    return {"message": "Search history cleared."}
