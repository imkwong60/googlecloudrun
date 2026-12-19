from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from paddleocr import PaddleOCR
import shutil
import os
import uuid

app = FastAPI(title="Receipt OCR API")

# 允許所有來源跨網域呼叫
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化 PaddleOCR（中英文模型）
ocr = PaddleOCR(use_angle_cls=True, lang="ch")

@app.get("/")
def health_check():
    return {"status": "ok", "message": "PaddleOCR API is running"}

@app.post("/scan")
async def scan_receipt(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="請上傳圖片檔案")

    # 產生暫存檔名避免多人同時上傳時衝突
    file_ext = os.path.splitext(file.filename)[1] or ".jpg"
    temp_path = f"/tmp/{uuid.uuid4()}{file_ext}"

    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # 執行 OCR 辨識
        result = ocr.ocr(temp_path, cls=True)

        extracted_data = []
        if result and result[0]:
            for line in result[0]:
                box = line[0]       # 文字四個角的座標
                text = line[1][0]   # 辨識出的文字內容
                conf = line[1][1]   # 信心度 (0~1)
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
        # 辨識完成後刪除暫存圖片，釋放空間
        if os.path.exists(temp_path):
            os.remove(temp_path)
