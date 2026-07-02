# 🥗 NutriBot — AI Nutrition Agent
### Powered by IBM Watsonx.ai · Granite LLM · Flask · Bootstrap 5

A fully-featured, AI-powered nutrition companion that generates personalised meal plans, performs calorie and BMI calculations, supports Indian food preferences, and offers family nutrition planning — all through a modern, dark-mode-ready chat UI.

---

## 📁 Project Structure

```
nutrition-agent/
├── app.py                  ← Flask backend + Watsonx.ai Granite integration
├── requirements.txt        ← Python dependencies
├── .env.example            ← Environment variable template
├── .env                    ← Your secrets (DO NOT commit)
├── templates/
│   └── index.html          ← Full responsive SPA frontend
└── static/
    ├── css/
    │   └── style.css       ← Custom styles + dark mode + animations
    └── js/
        └── app.js          ← Chat, BMI, meal planner, family logic
```

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 💬 **AI Chat** | Real-time conversation with IBM Granite via Watsonx.ai |
| 📊 **Nutrition Dashboard** | Calorie targets, macro breakdown, daily food recommendations |
| 📅 **Meal Planner** | AI-generated 1/3/7-day meal plans with Indian cuisine focus |
| ⚖️ **BMI Calculator** | Instant BMI with colour-coded categories and advice |
| 🔥 **Calorie Calculator** | Harris-Benedict BMR + TDEE with macro targets |
| 👨‍👩‍👧‍👦 **Family Profiles** | Per-member nutrition plan + unified family meal suggestions |
| 👤 **My Profile** | Personalises all AI responses (age, weight, goal, diet, allergies) |
| 🌙 **Dark Mode** | Full dark theme, persisted via localStorage |
| 📱 **Mobile Responsive** | Works seamlessly on phones, tablets, and desktops |

---

## 🚀 Quick Start

### 1. Clone / copy the project

```bash
cd "Nutrition agent"
```

### 2. Create and activate a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
# Copy the template
cp .env.example .env
```

Open `.env` and fill in your IBM Cloud credentials:

```env
IBM_API_KEY=your_ibm_api_key_here
WATSONX_PROJECT_ID=your_watsonx_project_id_here
WATSONX_URL=https://us-south.ml.cloud.ibm.com
FLASK_SECRET_KEY=some_long_random_string_here
FLASK_DEBUG=False
FLASK_PORT=5000
```

#### Getting IBM Credentials

| Credential | Where to find it |
|-----------|-----------------|
| `IBM_API_KEY` | [IBM Cloud Console](https://cloud.ibm.com) → Manage → IAM → API Keys → Create |
| `WATSONX_PROJECT_ID` | [watsonx.ai](https://dataplatform.cloud.ibm.com) → Projects → Your Project → Manage → General → Project ID |
| `WATSONX_URL` | Choose your region — `us-south`, `eu-de`, `eu-gb`, `jp-tok` |

### 5. Run the application

```bash
python app.py
```

Open your browser at **http://localhost:5000** 🎉

---

## 🤖 Customising Agent Behaviour (AGENT_INSTRUCTIONS)

All agent behaviour is defined in the `AGENT_INSTRUCTIONS` dictionary at the top of [`app.py`](app.py). No prompt engineering knowledge needed — just edit the values:

```python
AGENT_INSTRUCTIONS = {
    # Change the agent's persona / name
    "role": "You are NutriBot, a warm nutrition expert...",

    # Adjust the tone (formal, casual, motivating...)
    "tone": "Communicate in a friendly, encouraging tone...",

    # Add/remove diet specialisations
    "specialisations": [
        "Indian regional cuisines",
        "Diabetic-friendly meal planning",
        ...
    ],

    # Indian food context — injected into every prompt
    "indian_food_context": "Prioritise Indian foods...",

    # Safety rules — never remove medical disclaimers!
    "safety_rules": "Always recommend consulting a doctor...",

    # Meal plan output format
    "meal_plan_format": "Structure as Early Morning → Breakfast → ...",

    # Response length guidance
    "response_length": "For simple questions: 3-5 sentences...",
}
```

---

## 🔄 Changing the Granite Model

In [`app.py`](app.py), find the `query_granite()` function and change the `model_id`:

```python
model = ModelInference(
    model_id="ibm/granite-13b-instruct-v2",   # ← change this
    ...
)
```

Available IBM Granite models (check your Watsonx.ai region):

| Model ID | Best For |
|----------|---------|
| `ibm/granite-13b-instruct-v2` | General instruction following |
| `ibm/granite-20b-multilingual` | Multi-language support |
| `ibm/granite-34b-code-instruct` | Structured/tabular output |

---

## 🌐 Deployment

### Option A — Gunicorn (Linux/macOS production)

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Option B — Render.com (free tier)

1. Push your project to GitHub (make sure `.env` is in `.gitignore`)
2. Create a new **Web Service** on [render.com](https://render.com)
3. Set **Build Command**: `pip install -r requirements.txt`
4. Set **Start Command**: `gunicorn app:app`
5. Add all `.env` variables under **Environment** → **Add Environment Variable**

### Option C — IBM Code Engine (IBM Cloud native)

```bash
# Install IBM Cloud CLI + Code Engine plugin
ibmcloud login
ibmcloud ce project create --name nutribot
ibmcloud ce app create \
  --name nutribot \
  --image your-registry/nutribot:latest \
  --env IBM_API_KEY=xxx \
  --env WATSONX_PROJECT_ID=yyy \
  --env WATSONX_URL=https://us-south.ml.cloud.ibm.com \
  --min-scale 1
```

### Option D — Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

```bash
docker build -t nutribot .
docker run -p 5000:5000 --env-file .env nutribot
```

---

## 🚀 Push to GitHub

```bash
# 1. Create a NEW empty repo on github.com (do NOT tick "Add README")
#    Copy the repo URL, e.g. https://github.com/your-username/nutribot.git

# 2. Add the remote and push (run in this folder)
git remote add origin https://github.com/your-username/nutribot.git
git branch -M main
git push -u origin main
```

> ✅ `.env` is already in `.gitignore` and has **never been committed** — your API keys are safe.
> Every future `git push` will also skip `.env` automatically.

---

## 🔒 Security Notes

- **`.env` is git-ignored** — it will never be pushed to GitHub
- **`.env.example`** is committed with empty placeholder values — safe to share
- Use a strong, random `FLASK_SECRET_KEY` (minimum 32 characters)
- Set `FLASK_DEBUG=False` in production
- For production, consider moving API keys to IBM Secrets Manager or a vault

---

## 🛠 Development Notes

The app includes a **mock response fallback** when the `ibm-watsonx-ai` package is unavailable or credentials are not yet configured. This lets you develop/test the UI without consuming Watsonx.ai tokens.

To force mock mode (for UI testing), simply leave `IBM_API_KEY` empty in `.env`.

---

## 📋 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Send message to Granite LLM |
| `POST` | `/api/profile` | Save user profile to session |
| `POST` | `/api/bmi` | Calculate BMI |
| `POST` | `/api/calories` | Calculate BMR/TDEE/macros |
| `POST` | `/api/family` | Generate family nutrition plan |
| `POST` | `/api/quick-plan` | Generate quick meal plan |
| `POST` | `/api/reset` | Clear conversation history |

---

## 🙏 Credits

Built with:
- [IBM Watsonx.ai](https://www.ibm.com/products/watsonx-ai) — Granite LLM
- [Flask](https://flask.palletsprojects.com/) — Python web framework
- [Bootstrap 5](https://getbootstrap.com/) — Responsive UI
- [Marked.js](https://marked.js.org/) — Markdown rendering
- [Bootstrap Icons](https://icons.getbootstrap.com/) — UI icons
