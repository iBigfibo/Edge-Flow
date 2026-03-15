"""EdgeFlow AI — OCR Screenshot Parser Routes"""
from fastapi import APIRouter, HTTPException, UploadFile, File
from app.modules.ocr.parser import OCRParser

router = APIRouter()

@router.post("/parse")
async def parse_screenshot(file: UploadFile = File(...)):
    """Upload a screenshot of a betting slip to extract structured ticket data."""
    try:
        content = await file.read()
        parser = OCRParser()
        return parser.parse_image(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
