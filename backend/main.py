from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.design_api import router
from app.api.playtest_api import router as playtest_router

app = FastAPI(title="Boardgame AI Editor")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(playtest_router)


@app.get("/")
def root():

    return {"message": "Boardgame AI Agent Running"}
