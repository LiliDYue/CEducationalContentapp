"""
Educational Content Platform
"""

import boto3
import uvicorn
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
import os

app = FastAPI(title="Educational Content Platform")

s3_client = boto3.client("s3")
BUCKET_NAME = "educational-content-bb"


@app.post("/upload")
async def upload_file(
    role: str = Form(...),
    nickname: str = Form(...),
    topic: str = Form(...),
    file: UploadFile = File(...)
):

    allowed_extensions = {".pdf", ".doc", ".docx"}

    file_extension = "." + file.filename.split(".")[-1].lower()

    if file_extension not in allowed_extensions:
        return {"error": "Solo se permiten PDF, DOC, DOCX"}

    if role not in ["profesor", "alumno"]:
        return {"error": "Rol inválido"}

    try:
        contents = await file.read()

        # Construcción de clave tipo carpeta
        s3_key = f"{role}/{nickname}/{topic}/{file.filename}"

        s3_client.put_object(
            Bucket=BUCKET_NAME,
            Key=s3_key,
            Body=contents,
            ContentType=file.content_type
        )

        return {
            "message": "Archivo subido correctamente",
            "key": s3_key
        }

    except Exception as e:
        return {"error": str(e)}


@app.get("/list")
def list_files(role: str = None, nickname: str = None, topic: str = None):

    try:
        response = s3_client.list_objects_v2(Bucket=BUCKET_NAME)
        objects = response.get("Contents", [])

        files = []

        for obj in objects:
            key = obj["Key"]
            parts = key.split("/")

            if len(parts) < 4:
                continue

            file_role, file_nickname, file_topic, file_name = parts

            # Filtros
            if role and role != file_role:
                continue
            if nickname and nickname != file_nickname:
                continue
            if topic and topic != file_topic:
                continue

            files.append({
                "role": file_role,
                "nickname": file_nickname,
                "topic": file_topic,
                "filename": file_name,
                "key": key
            })

        return {"files": files}

    except Exception as e:
        return {"error": str(e)}


@app.get("/view/{file_path:path}")
def view_file(file_path: str):

    try:
        response = s3_client.get_object(Bucket=BUCKET_NAME, Key=file_path)

        return StreamingResponse(
            response["Body"].iter_chunks(8192),
            media_type=response.get("ContentType"),
            headers={
                "Content-Disposition": f"inline; filename={file_path.split('/')[-1]}"
            }
        )

    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


app.mount("/", StaticFiles(directory="static", html=True), name="static")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
