from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from paddleocr import PaddleOCR
import shutil
import os
import uuid

app = FastAPI(title="Receipt OCR API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 唔好喺 module level 初始化
ocr = None

def get_ocr():
    global ocr
    if ocr is None:
        ocr = PaddleOCR(use_angle_cls=True, lang="ch", show_log=False)
    return ocr

@app.get("/")
def health_check():
    return {"status": "ok", "message": "PaddleOCR API is running"}

@app.post("/scan")
async def scan_receipt(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="請上傳圖片檔案")

    file_ext = os.path.splitext(file.filename)[1] or ".jpg"
    temp_path = f"/tmp/{uuid.uuid4()}{file_ext}"

    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        result = get_ocr().ocr(temp_path, cls=True)

        extracted_data = []
        if result and result[0]:
            for line in result[0]:
                box = line[0]
                text = line[1][0]
                conf = line[1][1]
                extracted_data.append({
                    "text": text,
                    "confidence": round(float(conf), 4),
                    "box": box
                })

        return {
            "success": True,
            "filename": file.filename,
            "lines": extracted_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
