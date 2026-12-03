"""Shopping API routes."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from ..dependencies import Db, Me, lock_group, member
from ..models import Item, User
from ..schemas import ItemInput

router = APIRouter()


@router.post("/api/groups/{gid}/items", status_code=201)
def add_item(gid: int, data: ItemInput, db: Db, u: Me):
    member(db, gid, u.id)
    i = Item(group_id=gid, name=data.name, quantity=data.quantity)
    db.add(i)
    db.commit()
    return {"id": i.id}


def item_for_write(db, gid, iid, uid):
    lock_group(db, gid, uid)
    item = db.scalar(select(Item).where(Item.id == iid, Item.group_id == gid))
    if not item:
        raise HTTPException(404, "Item not found")
    if item.bought:
        raise HTTPException(409, "This item has already been bought")
    return item


@router.patch("/api/groups/{gid}/items/{iid}")
def edit_item(gid: int, iid: int, data: ItemInput, db: Db, u: Me):
    i = item_for_write(db, gid, iid, u.id)
    i.name, i.quantity = data.name, data.quantity
    db.commit()
    return {"ok": True}


@router.delete("/api/groups/{gid}/items/{iid}")
def remove_item(gid: int, iid: int, db: Db, u: Me):
    i = item_for_write(db, gid, iid, u.id)
    db.delete(i)
    db.commit()
    return {"ok": True}


@router.post("/api/groups/{gid}/items/{iid}/{action}")
def item_action(gid: int, iid: int, action: str, db: Db, u: Me):
    i = item_for_write(db, gid, iid, u.id)
    if action == "claim":
        if i.claimed_by and i.claimed_by != u.id:
            raise HTTPException(409, f"Already claimed by {db.get(User, i.claimed_by).name}")
        i.claimed_by = u.id
    elif action == "release":
        if i.claimed_by != u.id:
            raise HTTPException(403, "You can only release your own claim")
        i.claimed_by = None
    elif action == "bought":
        i.bought = True
    else:
        raise HTTPException(404, "Unknown action")
    db.commit()
    return {"ok": True}
