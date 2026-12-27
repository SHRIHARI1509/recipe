"""FastAPI service for recipe management."""
import sqlite3
from contextlib import asynccontextmanager
from typing import Literal, Annotated
from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, StringConstraints, Field
from backend import database

class RecipeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recipe_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    cuisine: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    difficulty: Literal["Easy", "Medium", "Hard"]
    cooking_time_minutes: Annotated[int, Field(strict=True, ge=1, le=1440)]

class Recipe(RecipeInput):
    recipe_id: int

@asynccontextmanager
async def lifespan(app):
    database.initialize()
    yield

app = FastAPI(title="Recipe Collection API", version="1.0.0", lifespan=lifespan)

@app.exception_handler(sqlite3.Error)
async def database_error(request: Request, exc: sqlite3.Error):
    return JSONResponse(status_code=503, content={"detail": "Database operation failed. Please try again."})

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/recipes", response_model=Recipe, status_code=201)
def create_recipe(recipe: RecipeInput):
    return database.create(recipe.model_dump())

@app.get("/recipes", response_model=list[Recipe])
def view_recipes(search: str = Query("", max_length=120), cuisine: str = Query("", max_length=80),
                 difficulty: Literal["Easy", "Medium", "Hard"] | None = None):
    return database.list_all(search.strip(), cuisine.strip(), difficulty or "")

@app.get("/recipes/{recipe_id}", response_model=Recipe)
def get_recipe(recipe_id: int):
    result = database.get(recipe_id)
    if result is None:
        raise HTTPException(404, "Recipe not found")
    return result

@app.put("/recipes/{recipe_id}", response_model=Recipe)
def update_recipe(recipe_id: int, recipe: RecipeInput):
    result = database.update(recipe_id, recipe.model_dump())
    if result is None:
        raise HTTPException(404, "Recipe not found")
    return result

@app.delete("/recipes/{recipe_id}", status_code=204)
def delete_recipe(recipe_id: int):
    if not database.delete(recipe_id):
        raise HTTPException(404, "Recipe not found")
    return Response(status_code=204)

@app.get("/analytics")
def get_analytics():
    return database.analytics()
