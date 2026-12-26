from fastapi import FastAPI

app = FastAPI()


@app.get("/sparql")
async def get_sparql():
    return {"message": "Hello World"}


@app.post("/sparql")
async def post_sparql():
    return {"message": "Hello World"}
