from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Request
from fastapi.responses import StreamingResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
import cv2
import numpy as np
import io
import os

from steganography.encode import insert as stego_insert
from steganography.decode import extract as stego_extract

# 10MB memory-safety hardware bound limit
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024 

app = FastAPI(title="Image Steganography API")
os.makedirs("static", exist_ok=True)

# SECURITY MITIGATION: Strict Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net; font-src 'self' https://fonts.gstatic.com https://cdn.jsdelivr.net; img-src 'self' data: blob:;"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    return response

app.mount("/static", StaticFiles(directory="static", html=True), name="static")

@app.post("/api/encode")
async def encode_image(
    image: UploadFile = File(...), 
    message: str = Form(...),
    password: str = Form(None)
):
    if not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="MIME signature invalid. Strict 'image/*' required.")

    contents = await image.read()
    
    # SECURITY MITIGATION: Hard-kill payload exceeding safe capacity to prevent OOM
    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Payload Too Large. Max size is 10MB.")

    nparr = np.frombuffer(contents, np.uint8)
    img_cv2 = cv2.imdecode(nparr, cv2.IMREAD_ANYCOLOR)
    
    if img_cv2 is None:
        raise HTTPException(status_code=400, detail="Malformed image matrix signature block.")

    try:
        # SECURITY MITIGATION: Offload heavy PBKDF2 cryptography & matrix modification to threadpool
        encoded_img_cv2 = await run_in_threadpool(stego_insert, img_cv2, message, password)
        
        # Offload encoding back to PNG bounds
        def _encode_to_png(img):
            success, buf = cv2.imencode(".png", img)
            if not success:
                raise ValueError("PNG codec failed.")
            return buf
            
        buffer = await run_in_threadpool(_encode_to_png, encoded_img_cv2)
        io_buf = io.BytesIO(buffer)
        
        filename = (image.filename or "unknown").split('.')[0]
        # Prevents directory traversal tricks inside Content-Disposition
        safe_filename = "".join([c for c in filename if c.isalpha() or c.isdigit()]).rstrip()
        
        return StreamingResponse(
            io_buf, 
            media_type="image/png", 
            headers={"Content-Disposition": f"attachment; filename=encoded_{safe_filename}.png"}
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/decode")
async def decode_image(
    image: UploadFile = File(...),
    password: str = Form(None)
):
    if not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="MIME signature invalid. Strict 'image/*' required.")
        
    contents = await image.read()
    
    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Payload Too Large. Max size is 10MB.")

    nparr = np.frombuffer(contents, np.uint8)
    img_cv2 = cv2.imdecode(nparr, cv2.IMREAD_ANYCOLOR)
    
    if img_cv2 is None:
        raise HTTPException(status_code=400, detail="Malformed image matrix signature block.")

    try:
        # SECURITY MITIGATION: Threadpool extraction
        extracted_message = await run_in_threadpool(stego_extract, img_cv2, password)
        return JSONResponse(content={"message": extracted_message})
    except ValueError as ve:
        raise HTTPException(status_code=401, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Steganographic read error: {str(e)}")

@app.get("/")
async def root():
    return RedirectResponse(url="/static/index.html")
