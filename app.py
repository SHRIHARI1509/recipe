"""Streamlit UI; every database operation goes through HTTP."""
import os
import requests
import streamlit as st
import pandas as pd

API = os.environ.get("RECIPE_API_URL", "http://127.0.0.1:8000").rstrip("/")
DIFFICULTIES = ["Easy", "Medium", "Hard"]

st.set_page_config(page_title="Recipe Collection Manager", page_icon="🍲", layout="wide")
st.markdown("""<style>
.block-container {max-width: 1150px; padding-top: 2.2rem;}
[data-testid="stMetric"] {background: #fffdf8; border: 1px solid #dfd2bc; border-radius: 12px; padding: 1rem;}
[data-testid="stMetricValue"] {font-size: 1.7rem;}
[data-testid="stSidebar"] {border-right: 1px solid #dfd2bc;}
h1,h2,h3 {letter-spacing:-.035em;}
</style>""", unsafe_allow_html=True)

def request(method, path, **kwargs):
    try:
        response = requests.request(method, API + path, timeout=7, **kwargs)
        if not response.ok:
            detail = response.json().get("detail", "Request failed")
            if isinstance(detail, list):
                detail = "; ".join(str(x.get("msg", "Invalid input")) for x in detail)
            st.error(f"Could not complete request: {detail}")
            return None
        return True if response.status_code == 204 else response.json()
    except (requests.RequestException, ValueError):
        st.error("Cannot reach the recipe API. Start FastAPI on port 8000 and retry.")
        return None

def form_fields(prefix, recipe=None):
    recipe = recipe or {}
    name = st.text_input("Recipe name", value=recipe.get("recipe_name", ""), max_chars=120, key=prefix+"name")
    cuisine = st.text_input("Cuisine", value=recipe.get("cuisine", ""), max_chars=80, key=prefix+"cuisine")
    c1, c2 = st.columns(2)
    difficulty = c1.selectbox("Difficulty", DIFFICULTIES, index=DIFFICULTIES.index(recipe.get("difficulty", "Easy")), key=prefix+"difficulty")
    minutes = c2.number_input("Cooking time (minutes)", min_value=1, max_value=1440, step=1, value=recipe.get("cooking_time_minutes", 30), key=prefix+"minutes")
    return {"recipe_name": name.strip(), "cuisine": cuisine.strip(), "difficulty": difficulty, "cooking_time_minutes": int(minutes)}

def validate(data):
    if not data["recipe_name"] or not data["cuisine"]:
        st.error("Recipe name and cuisine are required.")
        return False
    return True

def show_table(records):
    columns = {"recipe_id": "ID", "recipe_name": "Recipe", "cuisine": "Cuisine", "difficulty": "Difficulty", "cooking_time_minutes": "Cooking time (min)"}
    st.dataframe(pd.DataFrame(records).rename(columns=columns)[list(columns.values())], hide_index=True, width="stretch")

with st.sidebar:
    st.title("🍲 Recipe Journal")
    st.caption("Your personal recipe collection")
    page = st.radio("Navigation", ["Dashboard", "Add recipe", "Manage recipes"], label_visibility="collapsed")
    st.divider()
    st.caption("Recipe Collection Manager")
    if request("GET", "/health") is not None:
        st.success("API connected")
    else:
        st.stop()

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

if page == "Dashboard":
    st.title("Your recipe collection")
    st.caption("Understand your collection at a glance.")
    stats = request("GET", "/analytics")
    if stats is not None:
        a, b, c = st.columns([1, 2, 1.2])
        a.metric("Total recipes saved", stats["total_recipes"])
        b.metric("Most common cuisine", ", ".join(stats["most_common_cuisines"]) or "—")
        c.metric("Average cooking time", f'{stats["average_cooking_time"]} min' if stats["average_cooking_time"] is not None else "—")
        st.divider()
        st.subheader("Cuisine-wise recipe count")
        if stats["cuisine_counts"]:
            frame = pd.DataFrame(stats["cuisine_counts"])
            st.bar_chart(frame, x="cuisine", y="count", color="#B75331", x_label="Cuisine", y_label="Recipes")
            st.dataframe(frame.rename(columns={"cuisine":"Cuisine","count":"Recipe count"}), hide_index=True, width="stretch")
        else:
            st.info("No recipes yet. Add your first recipe from the sidebar.")
        records = request("GET", "/recipes")
        if records:
            st.subheader("Recently added")
            show_table(records[:5])

elif page == "Add recipe":
    st.title("Add a recipe")
    st.caption("Save a dish with its cuisine, difficulty and cooking time.")
    with st.form("add", clear_on_submit=True):
        data = form_fields("add")
        submitted = st.form_submit_button("Save recipe", type="primary")
    if submitted and validate(data):
        result = request("POST", "/recipes", json=data)
        if result is not None:
            st.success(f'Recipe #{result["recipe_id"]} saved successfully.')

else:
    st.title("Manage recipes")
    st.caption("Explore, update or remove recipes from your collection.")
    stats = request("GET", "/analytics")
    if stats is not None:
        a, b, c = st.columns([2, 1, 1])
        search = a.text_input("Search recipe")
        cuisine = b.selectbox("Cuisine filter", ["All"] + [g["cuisine"] for g in stats["cuisine_counts"]])
        difficulty = c.selectbox("Difficulty filter", ["All"] + DIFFICULTIES)
        params = {"search": search}
        if cuisine != "All":
            params["cuisine"] = cuisine
        if difficulty != "All":
            params["difficulty"] = difficulty
        records = request("GET", "/recipes", params=params)
        if records:
            st.caption(f"{len(records)} matching recipe(s)")
            show_table(records)
            st.divider()
            by_id = {r["recipe_id"]: r for r in records}
            rid = st.selectbox("Choose a recipe to manage", list(by_id), format_func=lambda k: f'{by_id[k]["recipe_name"]} (#{k})')
            with st.form(f"edit-{rid}"):
                data = form_fields(f"edit-{rid}", by_id[rid])
                saved = st.form_submit_button("Update recipe", type="primary")
            if saved and validate(data):
                if request("PUT", f"/recipes/{rid}", json=data) is not None:
                    st.session_state.flash = "Recipe updated."
                    st.rerun()
            with st.expander("Delete recipe"):
                confirm = st.checkbox("I understand this will permanently remove the selected recipe.", key=f"confirm-{rid}")
                if st.button("Delete selected recipe", key=f"delete-{rid}", disabled=not confirm):
                    if request("DELETE", f"/recipes/{rid}") is not None:
                        st.session_state.flash = "Recipe deleted."
                        st.rerun()
        elif records == []:
            st.info("No recipes match your filters.")

