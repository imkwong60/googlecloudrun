from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from paddleocr import PaddleOCR
import shutil
import os
import uuid

app = FastAPI(title="Receipt OCR API")

# 允許所有來源跨網域呼叫（之後可改為你的 Vercel 網址以提升安全性）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化 PaddleOCR（容器啟動時會自動下載並快取中英文模型）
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
                box = line[0]       # 文字四個角的座標 [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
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
        # 辨識完成後刪除暫存圖片，節省空間
        if os.path.exists(temp_path):
            os.remove(temp_path)