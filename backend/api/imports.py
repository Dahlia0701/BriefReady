from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from ..auth.users import User, current_user
from ..importers import media, whatsapp
from .common import limit_rate, read_upload, write_log

router = APIRouter(prefix="/api/import")


@router.post("/whatsapp")
async def import_whatsapp(file: UploadFile = File(...), user: User | None = Depends(current_user)) -> dict:
    data = await read_upload(file, 5 * 1024 * 1024)
    try:
        rows = whatsapp.parse(whatsapp.read_file(file.filename or "", data))
    except whatsapp.ChatError as e:
        write_log(user, "chat import", "failed")
        raise HTTPException(400, str(e)) from e
    write_log(user, "chat import")
    return {"people": whatsapp.people(rows), "rows": rows[-1000:], "total": len(rows)}


@router.post("/media", dependencies=[Depends(limit_rate)])
def import_media(file: UploadFile = File(...), request_text: str = Form("", max_length=12000),
                 note: str = Form("", max_length=500), use_ai: bool = Form(False), user: User | None = Depends(current_user)) -> dict:
    data = file.file.read(media.MAX_BYTES + 1)
    if len(data) > media.MAX_BYTES:
        raise HTTPException(413, "This image is larger than 5 MB.")
    try:
        result = media.check(file.filename or "image", data, request_text, note, use_ai)
    except media.ImageError as e:
        write_log(user, "image import", "failed")
        raise HTTPException(400, str(e)) from e
    write_log(user, "image import", result["read_by"])
    return result
