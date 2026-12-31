# HealthBuddy: AI-Driven Health Chatbot for Disease Awareness
**Python · Flask · NLP (TF-IDF, rule-based NER) · MySQL**

A multilingual chatbot that explains diseases, symptoms and prevention, runs a follow-up
symptom checker, busts health myths, detects emergencies and shows seasonal alerts.
It includes an admin analytics dashboard.

## Features
| Feature | How it works |
|---|---|
| Disease awareness | 16 diseases in MySQL (symptoms, prevention, when to see a doctor, source) |
| Symptom checker with follow-up questions | Symptom lexicon with negation handling, ranking against `disease_symptom_map`, asks up to 3 follow-ups |
| Emergency detection | Regex rules for chest pain, can't breathe, stroke, suicide etc. show 108 / 112 / Tele-MANAS 14416 |
| Myth buster | TF-IDF cosine similarity over a `myths` table |
| Multilingual | English, Kannada, Hindi, Telugu, Tamil via `deep-translator` (needs internet) |
| Voice input / output | Browser Web Speech API (use Chrome or Edge) |
| Seasonal alerts | Month-based (monsoon / winter / summer) diseases banner |
| Typo tolerance | `difflib` fuzzy matching ("denge" -> Dengue) |
| Feedback loop | 👍 / 👎 stored in MySQL |
| Admin dashboard | `/admin`: charts, language usage, feedback, unanswered queries |

## Project structure
```
app.py            Flask routes (chat, feedback, admin)
nlp_engine.py     NLP pipeline and symptom checker
symptom_lexicon.py  symptom synonyms
translator.py     multilingual layer
db.py, config.py  database access and settings
schema.sql        MySQL tables
seed_data.py      diseases, symptoms, myths
init_db.py        creates tables and loads data
tests/evaluate.py accuracy test (labelled queries)
templates/, static/  chat UI and admin pages
```

## Setup (MySQL)
```bash
python -m venv venv
venv\Scripts\activate          # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt

# set your MySQL details (Windows CMD: use "set" instead of "export")
export MYSQL_USER=root
export MYSQL_PASSWORD=your_password

python init_db.py              # creates database + tables + data
python app.py                  # open http://127.0.0.1:5000
```
**Quick demo without MySQL:** `export DB_TYPE=sqlite`, then run the same two commands.

Admin dashboard: http://127.0.0.1:5000/admin (default password `admin123`; change it via `ADMIN_PASSWORD`).

## Test accuracy
```bash
python tests/evaluate.py
```
Prints intent and disease-detection accuracy on the labelled queries in the file.
Quote only the number you actually measure, and add more test queries to make it stronger.

## NLP pipeline (viva explanation)
1. **Normalise** text, then check **emergency** patterns first (safety priority).
2. **Myth detection** using TF-IDF vectors (unigrams + bigrams) and cosine similarity.
3. **Intent rules** (greeting, prevention, symptoms, doctor, helpline, seasonal).
4. **Entity recognition**: disease names, aliases and fuzzy matching; symptoms through a lexicon with negation ("no fever" is ignored).
5. **Symptom checker**: score = 0.6 x (matched / user symptoms) + 0.4 x (matched / disease symptoms), minus a penalty for denied symptoms. It asks the most discriminating follow-up question.
6. **TF-IDF fallback** retrieval over disease descriptions; otherwise logged as *unanswered* for the admin.

## Resume bullets (edit numbers to your real results)
- Built a multilingual AI health-awareness chatbot (English, Kannada, Hindi) with Python, Flask, NLP and MySQL covering 16 diseases.
- Implemented a follow-up symptom checker, TF-IDF myth buster and rule-based emergency detection with helpline guidance.
- Created an admin analytics dashboard (Chart.js) tracking usage, feedback and unanswered queries.

## Disclaimer
Provides general awareness information only, not medical diagnosis or treatment.
Content is based on general WHO / NHM / ICMR public guidance. Have a medical professional review it before any real deployment.
