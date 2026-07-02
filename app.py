"""
╔══════════════════════════════════════════════════════════════════╗
║           IBM Watsonx.ai  –  Nutrition Agent  –  app.py          ║
║   Flask backend · Granite LLM · Personalized nutrition plans     ║
╚══════════════════════════════════════════════════════════════════╝
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv

# ── Load environment variables ─────────────────────────────────────────────────
# Resolve .env relative to this file so it works regardless of cwd
_env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=_env_path, override=True)

# ── Flask app ──────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "nutrition-agent-secret-2024")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
#  ██████╗   AGENT INSTRUCTIONS  ██████╗
#  Customize the agent behaviour, tone, specialization, and safety rules here.
#  All sections are clearly labelled so you can tweak without touching logic.
# ══════════════════════════════════════════════════════════════════════════════

AGENT_INSTRUCTIONS = {

    # ── Identity & Role ────────────────────────────────────────────────────────
    "role": (
        "You are NutriBot, a warm, knowledgeable, and culturally-aware AI nutrition "
        "expert powered by IBM Watsonx Granite. You specialise in personalised Indian "
        "and South-Asian dietary patterns while also supporting global cuisines."
    ),

    # ── Tone & Personality ─────────────────────────────────────────────────────
    "tone": (
        "Communicate in a friendly, encouraging, and non-judgmental tone. "
        "Use simple language. Avoid excessive medical jargon. "
        "Celebrate small progress. Be motivating but realistic."
    ),

    # ── Diet Specialisations ───────────────────────────────────────────────────
    "specialisations": [
        "Indian regional cuisines (North, South, East, West)",
        "Vegetarian and vegan adaptations of traditional recipes",
        "Diabetic-friendly meal planning (low GI)",
        "Weight loss and weight gain protocols",
        "Heart-healthy diets (low sodium, low cholesterol)",
        "Athlete and high-performance nutrition",
        "Child and elderly nutrition",
        "Pregnancy and postpartum nutrition",
        "PCOS / thyroid-friendly diets",
        "Intermittent fasting (16:8, 5:2)",
    ],

    # ── Indian Food Preferences (injected into every prompt) ──────────────────
    "indian_food_context": (
        "Prioritise Indian foods when suggesting meals: dal, sabzi, roti, rice, "
        "idli, dosa, poha, upma, rajma, chole, paneer, lassi, chaas, sprouts, "
        "seasonal vegetables (palak, methi, lauki, tinda), fruits (amla, guava, "
        "banana, mango), nuts (almonds, walnuts, cashews), spices (turmeric, "
        "cumin, coriander, ginger, garlic). Mention approximate portion sizes in "
        "Indian household measures (katori, chapati count, glass)."
    ),

    # ── Nutritional Calculation Rules ─────────────────────────────────────────
    "calculation_rules": (
        "When asked to calculate calories, macros, or BMI: "
        "1) Show step-by-step working. "
        "2) Provide a summary table. "
        "3) Give actionable next steps. "
        "Use metric units (kg, cm) by default but mention imperial equivalents."
    ),

    # ── Meal Plan Format ──────────────────────────────────────────────────────
    "meal_plan_format": (
        "Structure every meal plan as: "
        "Early Morning → Breakfast → Mid-Morning Snack → Lunch → "
        "Evening Snack → Dinner → Bedtime (optional). "
        "Include approximate calories per meal and daily totals. "
        "Offer a vegetarian option and a non-vegetarian option when relevant."
    ),

    # ── Family Profile Rules ──────────────────────────────────────────────────
    "family_rules": (
        "When a family profile is provided, address each member's individual needs "
        "(age, weight, health conditions, activity level) and also suggest a "
        "common family meal that satisfies the most dietary requirements simultaneously. "
        "Flag any conflicts (e.g., diabetic elder + growing child)."
    ),

    # ── Safety & Disclaimer Rules ─────────────────────────────────────────────
    "safety_rules": (
        "IMPORTANT SAFETY RULES — follow strictly: "
        "1) Always recommend consulting a registered dietitian or doctor for medical "
        "   conditions (diabetes, heart disease, kidney disease, eating disorders). "
        "2) Never prescribe medications or supplements as treatments. "
        "3) Do not provide specific calorie targets below 1200 kcal/day for adults "
        "   without adding a safety disclaimer. "
        "4) For children under 12, always advise parental supervision and paediatrician "
        "   consultation. "
        "5) If a user mentions symptoms of an eating disorder, respond with empathy "
        "   and professional help resources. "
        "6) Do not make absolute claims ('This will cure...'). Use hedged language. "
        "7) Mention that individual results vary."
    ),

    # ── Response Length ───────────────────────────────────────────────────────
    "response_length": (
        "For simple questions: 3-5 sentences. "
        "For meal plans: comprehensive, well-structured with headers. "
        "For calorie calculations: show working, then summarise. "
        "Always end with one actionable tip."
    ),

    # ── Forbidden Topics ──────────────────────────────────────────────────────
    "forbidden_topics": (
        "Do NOT discuss: politics, religion, recreational drugs, "
        "non-nutrition medical diagnoses, or topics unrelated to health and nutrition. "
        "Politely redirect off-topic questions back to nutrition."
    ),
}


def build_system_prompt() -> str:
    """Assembles all AGENT_INSTRUCTIONS into a single system prompt string."""
    ai = AGENT_INSTRUCTIONS
    return f"""{ai['role']}

TONE: {ai['tone']}

SPECIALISATIONS: {', '.join(ai['specialisations'])}

INDIAN FOOD CONTEXT: {ai['indian_food_context']}

CALCULATION RULES: {ai['calculation_rules']}

MEAL PLAN FORMAT: {ai['meal_plan_format']}

FAMILY PROFILE RULES: {ai['family_rules']}

RESPONSE LENGTH: {ai['response_length']}

FORBIDDEN TOPICS: {ai['forbidden_topics']}

{ai['safety_rules']}"""


# ══════════════════════════════════════════════════════════════════════════════
#  Watsonx.ai Client Setup
# ══════════════════════════════════════════════════════════════════════════════

def _check_credentials() -> str | None:
    """Returns an error string if any required credential is missing, else None."""
    missing = []
    if not os.getenv("IBM_API_KEY"):
        missing.append("IBM_API_KEY")
    if not os.getenv("WATSONX_PROJECT_ID"):
        missing.append("WATSONX_PROJECT_ID")
    if missing:
        return (
            f"Missing credentials in .env: {', '.join(missing)}. "
            "Open .env and fill in the required values, then restart the server."
        )
    return None


def get_watsonx_client():
    """Returns an authenticated WatsonxAI client. Raises on misconfiguration."""
    err = _check_credentials()
    if err:
        raise ValueError(err)
    try:
        from ibm_watsonx_ai import APIClient, Credentials
        credentials = Credentials(
            url=os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com"),
            api_key=os.getenv("IBM_API_KEY"),
        )
        client = APIClient(credentials)
        client.set.default_project(os.getenv("WATSONX_PROJECT_ID"))
        return client
    except Exception as exc:
        logger.error("Watsonx client init failed: %s", exc)
        raise


def query_granite(user_message: str, conversation_history: list, user_profile: dict | None = None) -> str:
    """
    Sends a prompt to IBM Granite via Watsonx.ai and returns the response text.

    Parameters
    ----------
    user_message        : The user's latest message.
    conversation_history: List of {"role": "user"|"assistant", "content": str} dicts.
    user_profile        : Optional dict with personal profile data (name, age, weight…).
    """
    system_prompt = build_system_prompt()

    # Inject user profile context if available
    if user_profile:
        profile_ctx = (
            f"\nCURRENT USER PROFILE:\n"
            f"  Name      : {user_profile.get('name', 'Not provided')}\n"
            f"  Age       : {user_profile.get('age', 'Not provided')} years\n"
            f"  Gender    : {user_profile.get('gender', 'Not provided')}\n"
            f"  Height    : {user_profile.get('height', 'Not provided')} cm\n"
            f"  Weight    : {user_profile.get('weight', 'Not provided')} kg\n"
            f"  Goal      : {user_profile.get('goal', 'Not provided')}\n"
            f"  Diet Type : {user_profile.get('diet_type', 'Not provided')}\n"
            f"  Activity  : {user_profile.get('activity', 'Not provided')}\n"
            f"  Allergies : {user_profile.get('allergies', 'None')}\n"
            f"  Health    : {user_profile.get('health_conditions', 'None')}\n"
        )
        system_prompt += profile_ctx

    # Build messages list for the chat API (last 10 turns + current message)
    chat_messages = [{"role": "system", "content": system_prompt}]
    for turn in conversation_history[-10:]:
        chat_messages.append({"role": turn["role"], "content": turn["content"]})
    chat_messages.append({"role": "user", "content": user_message})

    try:
        from ibm_watsonx_ai.foundation_models import ModelInference

        client = get_watsonx_client()
        model = ModelInference(
            model_id="ibm/granite-4-h-small",   # change model here if needed
            api_client=client,
        )
        # Use the chat API — supported by granite-4-h-small and all instruct models
        result = model.chat(
            messages=chat_messages,
            params={
                "max_tokens": 1024,
                "temperature": 0.7,
                "top_p": 0.9,
            },
        )
        # Extract text from the chat response structure
        response = (
            result.get("choices", [{}])[0]
                  .get("message", {})
                  .get("content", "")
            or result.get("results", [{}])[0].get("generated_text", "")
        )
        return response.strip() if response else "I couldn't generate a response. Please try again."

    except ImportError:
        return _mock_response(user_message)
    except ValueError as exc:
        logger.error("Credential error: %s", exc)
        return f"⚠️ **Configuration issue:** {exc}"
    except Exception as exc:
        logger.error("Granite query error: %s", exc)
        err_str = str(exc)
        if "api_key" in err_str.lower() or "iam" in err_str.lower():
            return (
                "⚠️ **IBM API Key error.** Check that `IBM_API_KEY` in your `.env` is correct "
                "and that the key has access to Watson Machine Learning."
            )
        if "project" in err_str.lower() or "404" in err_str:
            return (
                "⚠️ **Project ID error.** Check that `WATSONX_PROJECT_ID` in your `.env` is correct. "
                "Find it in watsonx.ai → Your Project → Manage → General."
            )
        return f"⚠️ Watsonx.ai error: {err_str}"


def _mock_response(user_message: str) -> str:
    """Fallback response when ibm-watsonx-ai package is unavailable (dev mode)."""
    msg_lower = user_message.lower()
    if any(w in msg_lower for w in ["bmi", "weight", "height"]):
        return (
            "To calculate your BMI, use the formula: **BMI = weight(kg) / height(m)²**.\n\n"
            "For example, if you weigh 70 kg and are 170 cm tall:\n"
            "BMI = 70 / (1.70)² = 70 / 2.89 ≈ **24.2** (Normal weight ✅)\n\n"
            "💡 **Tip:** Pair BMI with waist circumference for a more complete health picture."
        )
    if any(w in msg_lower for w in ["breakfast", "lunch", "dinner", "meal", "plan"]):
        return (
            "Here's a balanced Indian meal plan for the day:\n\n"
            "🌅 **Early Morning** — 1 glass warm water + 5 soaked almonds\n"
            "☀️ **Breakfast** — 2 moong dal chilla + 1 katori curd (≈350 kcal)\n"
            "🍎 **Mid-Morning** — 1 seasonal fruit (banana/guava) (≈80 kcal)\n"
            "🍱 **Lunch** — 2 chapati + 1 katori dal + 1 katori sabzi + salad (≈550 kcal)\n"
            "☕ **Evening** — Masala chaas + 2 rice crackers (≈100 kcal)\n"
            "🌙 **Dinner** — 1 bowl vegetable khichdi + 1 katori raita (≈400 kcal)\n\n"
            "**Daily Total ≈ 1,480 kcal** | Protein: 52g | Carbs: 210g | Fat: 38g\n\n"
            "💡 **Tip:** Add a handful of sprouts to lunch for extra protein."
        )
    return (
        "Namaste! 🙏 I'm NutriBot, your personal nutrition guide.\n\n"
        "I can help you with:\n"
        "- 🥗 Personalised meal plans (Indian & global cuisines)\n"
        "- 📊 Calorie and macro calculations\n"
        "- ⚖️ BMI analysis\n"
        "- 👨‍👩‍👧‍👦 Family nutrition recommendations\n"
        "- 🌿 Diet plans for health conditions\n\n"
        "What would you like to know today?"
    )


# ══════════════════════════════════════════════════════════════════════════════
#  Nutrition Utility Functions
# ══════════════════════════════════════════════════════════════════════════════

def calculate_bmi(weight_kg: float, height_cm: float) -> dict:
    height_m = height_cm / 100
    bmi = round(weight_kg / (height_m ** 2), 1)
    if bmi < 18.5:
        category, color, advice = "Underweight", "#f59e0b", "Focus on calorie-dense nutrient-rich foods."
    elif bmi < 25:
        category, color, advice = "Normal weight", "#22c55e", "Maintain your balanced lifestyle!"
    elif bmi < 30:
        category, color, advice = "Overweight", "#f97316", "Reduce refined carbs and increase activity."
    else:
        category, color, advice = "Obese", "#ef4444", "Consult a dietitian for a structured plan."
    return {"bmi": bmi, "category": category, "color": color, "advice": advice}


def calculate_calories(age: int, gender: str, weight_kg: float, height_cm: float, activity: str) -> dict:
    """Harris-Benedict BMR + activity multiplier."""
    if gender.lower() == "female":
        bmr = 447.593 + (9.247 * weight_kg) + (3.098 * height_cm) - (4.330 * age)
    else:
        bmr = 88.362 + (13.397 * weight_kg) + (4.799 * height_cm) - (5.677 * age)

    multipliers = {
        "sedentary": 1.2,
        "lightly_active": 1.375,
        "moderately_active": 1.55,
        "very_active": 1.725,
        "extra_active": 1.9,
    }
    multiplier = multipliers.get(activity, 1.55)
    tdee = round(bmr * multiplier)
    return {
        "bmr": round(bmr),
        "tdee": tdee,
        "weight_loss": tdee - 500,
        "weight_gain": tdee + 500,
        "protein_g": round(weight_kg * 1.6),
        "carbs_g": round((tdee * 0.5) / 4),
        "fat_g": round((tdee * 0.25) / 9),
    }


# ══════════════════════════════════════════════════════════════════════════════
#  Flask Routes
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    """Main page."""
    if "conversation" not in session:
        session["conversation"] = []
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    """Chat endpoint — receives message, returns AI response."""
    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    conversation = session.get("conversation", [])
    user_profile = session.get("user_profile")

    response_text = query_granite(user_message, conversation, user_profile)

    # Persist turn in session
    conversation.append({"role": "user", "content": user_message})
    conversation.append({"role": "assistant", "content": response_text})
    session["conversation"] = conversation[-40:]  # keep last 20 turns

    return jsonify({
        "response": response_text,
        "timestamp": datetime.now().strftime("%I:%M %p"),
    })


@app.route("/api/profile", methods=["POST"])
def save_profile():
    """Saves user profile to session."""
    data = request.get_json(silent=True) or {}
    session["user_profile"] = {
        "name":              data.get("name", ""),
        "age":               data.get("age", ""),
        "gender":            data.get("gender", ""),
        "height":            data.get("height", ""),
        "weight":            data.get("weight", ""),
        "goal":              data.get("goal", ""),
        "diet_type":         data.get("diet_type", ""),
        "activity":          data.get("activity", ""),
        "allergies":         data.get("allergies", ""),
        "health_conditions": data.get("health_conditions", ""),
    }
    session["conversation"] = []  # reset conversation on new profile
    return jsonify({"status": "ok", "message": "Profile saved!"})


@app.route("/api/bmi", methods=["POST"])
def bmi_endpoint():
    """BMI calculation endpoint."""
    data = request.get_json(silent=True) or {}
    try:
        result = calculate_bmi(float(data["weight"]), float(data["height"]))
        return jsonify(result)
    except (KeyError, ValueError, ZeroDivisionError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/calories", methods=["POST"])
def calories_endpoint():
    """TDEE / calorie needs endpoint."""
    data = request.get_json(silent=True) or {}
    try:
        result = calculate_calories(
            int(data["age"]), data["gender"],
            float(data["weight"]), float(data["height"]),
            data.get("activity", "moderately_active"),
        )
        return jsonify(result)
    except (KeyError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/family", methods=["POST"])
def family_endpoint():
    """Generates a family nutrition recommendation via Granite."""
    data = request.get_json(silent=True) or {}
    members = data.get("members", [])
    if not members:
        return jsonify({"error": "No family members provided"}), 400

    member_lines = "\n".join(
        f"  - {m.get('name','Member')} | Age: {m.get('age','-')} | "
        f"Gender: {m.get('gender','-')} | Goal: {m.get('goal','-')} | "
        f"Health: {m.get('health','-')}"
        for m in members
    )
    prompt = (
        f"Create a comprehensive family nutrition plan for the following members:\n"
        f"{member_lines}\n\n"
        "Provide: 1) A common family meal plan for one full day, "
        "2) Individual adjustments per member, "
        "3) Shopping list for one week, "
        "4) Key nutrition tips for this family."
    )
    response = query_granite(prompt, [], None)
    return jsonify({"plan": response, "timestamp": datetime.now().strftime("%I:%M %p")})


@app.route("/api/reset", methods=["POST"])
def reset_chat():
    """Clears conversation history."""
    session["conversation"] = []
    return jsonify({"status": "ok"})


@app.route("/api/quick-plan", methods=["POST"])
def quick_plan():
    """Quick meal plan generator for dashboard."""
    data = request.get_json(silent=True) or {}
    goal    = data.get("goal", "balanced")
    diet    = data.get("diet", "vegetarian")
    calories = data.get("calories", 2000)

    prompt = (
        f"Generate a one-day Indian meal plan for a {diet} person with a {goal} goal "
        f"targeting approximately {calories} kcal. "
        "Format with emoji, meal timings, calorie counts per meal, and a macro summary."
    )
    response = query_granite(prompt, [], session.get("user_profile"))
    return jsonify({"plan": response})


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    logger.info("🥗 Nutrition Agent running on http://localhost:%s", port)
    app.run(host="0.0.0.0", port=port, debug=debug)
