from fastapi import FastAPI
from api.recommend import app as recommend_app

app = FastAPI()

app.mount("/", recommend_app)