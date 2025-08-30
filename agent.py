from nearai.agents.environment import Environment
import requests
import json
import time
from typing import List, Dict, Optional

BASE_URL = "https://api.jikan.moe/v4"

def get_anime_recommendations_tool(anime_name: str) -> str:
    """Search for an anime and return recommendations in one go."""
    try:
        time.sleep(1)
        search_response = requests.get(f"{BASE_URL}/anime", params={"q": anime_name, "limit": 1}, timeout=10)
        search_response.raise_for_status()
        search_data = search_response.json()
        
        if not search_data.get("data"):
            return json.dumps({"error": f"No anime found for: {anime_name}"})
        
        anime = search_data["data"][0]
        mal_id = anime.get("mal_id")
        anime_title = anime.get("title")
        
        time.sleep(1)
        rec_response = requests.get(f"{BASE_URL}/anime/{mal_id}/recommendations", timeout=10)
        rec_response.raise_for_status()
        rec_data = rec_response.json()
        
        recommendations = rec_data.get("data", [])
        
        if not recommendations:
            return json.dumps({
                "found_anime": anime_title,
                "message": "No recommendations found for this anime."
            })
        
        formatted_recs = []
        for rec in recommendations[:10]:
            entry = rec.get("entry", {})
            formatted_rec = {
                "title": entry.get("title"),
                "votes": rec.get("votes", 0)
            }
            formatted_recs.append(formatted_rec)
        
        # Sort by votes
        formatted_recs.sort(key=lambda x: x["votes"], reverse=True)
        
        return json.dumps({
            "found_anime": anime_title,
            "recommendations": formatted_recs
        }, indent=2)
        
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Request failed: {str(e)}"})
    except Exception as e:
        return json.dumps({"error": f"Unexpected error: {str(e)}"})

def get_anime_details_tool(anime_name: str) -> str:
    """Get detailed information about a specific anime."""
    try:
        # Search for the anime first
        time.sleep(1)
        search_response = requests.get(f"{BASE_URL}/anime", params={"q": anime_name, "limit": 1}, timeout=10)
        search_response.raise_for_status()
        search_data = search_response.json()
        
        if not search_data.get("data"):
            return json.dumps({"error": f"No anime found for: {anime_name}"})
        
        anime = search_data["data"][0]
        mal_id = anime.get("mal_id")
        
        # Get detailed info
        time.sleep(1)
        response = requests.get(f"{BASE_URL}/anime/{mal_id}", timeout=10)
        response.raise_for_status()
        data = response.json()
        
        anime_data = data.get("data", {})
        
        result = {
            "title": anime_data.get("title"),
            "title_english": anime_data.get("title_english"),
            "synopsis": anime_data.get("synopsis"),
            "score": anime_data.get("score"),
            "year": anime_data.get("year"),
            "episodes": anime_data.get("episodes"),
            "status": anime_data.get("status"),
            "genres": [genre["name"] for genre in anime_data.get("genres", [])],
            "studios": [studio["name"] for studio in anime_data.get("studios", [])]
        }
        
        return json.dumps(result, indent=2)
        
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Request failed: {str(e)}"})
    except Exception as e:
        return json.dumps({"error": f"Unexpected error: {str(e)}"})

def run(env: Environment):
    try:
        tool_registry = env.get_tool_registry()
        tool_registry.register_tool(get_anime_recommendations_tool)
        tool_registry.register_tool(get_anime_details_tool)
        
        messages = env.list_messages()
        
        system_message = {
            "role": "system",
            "content": """You are an Anime Recommendation AI assistant.

SIMPLE RULES:
- When user asks for recommendations/suggestions: Use get_anime_recommendations_tool(anime_name)
- When user asks for details/description/plot: Use get_anime_details_tool(anime_name)

The get_anime_recommendations_tool does everything automatically - it finds the anime and gets recommendations in one call.

Present recommendations in a friendly way, like:
"Based on [anime], here are some great recommendations:
- [Title] (recommended by X users)
- [Title] (recommended by X users)"

Be enthusiastic and helpful!"""
        }
        
        result = env.completions_and_run_tools(
            [system_message] + messages,
            tools=tool_registry.get_all_tool_definitions()
        )
        
        if isinstance(result, str):
            result = result[:16000]
            
        env.add_reply(result)
        env.request_user_input()
        
    except Exception as e:
        error_msg = f"An error occurred in the anime recommendation agent: {str(e)}"
        env.add_reply(error_msg)
        env.request_user_input()

run(env)