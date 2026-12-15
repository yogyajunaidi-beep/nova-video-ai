from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(
    title="NOVA VIDEO AI",
    description="Zero-cost, open-source AI video generation project",
    version="0.1.0",
)


class GenerateRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=3,
        max_length=2000,
        description="Text description of the video to generate",
    )
    duration_seconds: int = Field(default=5, ge=1, le=10)
    aspect_ratio: str = Field(default="16:9", pattern=r"^(16:9|9:16|1:1)$")


@app.get("/")
def root():
    return {
        "name": "NOVA VIDEO AI",
        "version": "0.1.0",
        "status": "running",
        "message": "Welcome to the NOVA API",
    }


@app.get("/health")
def health():
    return {"status": "ok", "api": "NOVA VIDEO AI"}


@app.get("/api/v1/generation/capabilities")
def generation_capabilities():
    return {
        "text_to_video": False,
        "image_to_video": False,
        "engine_status": "not_configured",
        "message": "The API foundation is ready. A video model and GPU worker must be connected before generation is available.",
    }


@app.post("/api/v1/generate")
def generate_video(request: GenerateRequest):
    # Video generation will be connected in a later development step.
    raise HTTPException(
        status_code=503,
        detail={
            "message": "The video generation engine is not connected yet.",
            "received_prompt": request.prompt,
            "next_step": "Connect an open-source video model and GPU worker.",
        },
    )
