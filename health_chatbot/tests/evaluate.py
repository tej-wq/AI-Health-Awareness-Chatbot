"""Measure intent-matching accuracy on a labelled query set.  Run: python tests/evaluate.py"""
import os, sys
os.environ.setdefault("DB_TYPE", "sqlite")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp_engine import HealthBot, new_state

# (query, expected intent, expected disease or None)
CASES = [
 ("hi", "greeting", None), ("hello there", "greeting", None), ("thanks a lot", "thanks", None), ("bye", "bye", None),
 ("what are the symptoms of dengue", "disease_symptoms", "Dengue"),
 ("how to prevent malaria", "disease_prevention", "Malaria"),
 ("tell me about typhoid", "disease_overview", "Typhoid"),
 ("what is diabetes", "disease_overview", "Diabetes"),
 ("when should I see a doctor for tuberculosis", "disease_doctor", "Tuberculosis"),
 ("how can I avoid getting the flu", "disease_prevention", "Influenza"),
 ("symptoms of covid", "disease_symptoms", "COVID-19"),
 ("prevention of hypertension", "disease_prevention", "Hypertension"),
 ("what is high blood pressure", "disease_overview", "Hypertension"),
 ("tell me about denge", "disease_overview", "Dengue"),
 ("signs of anaemia", "disease_symptoms", "Anemia"),
 ("how to prevent heatstroke", "disease_prevention", "Heat Stroke"),
 ("what is cholera", "disease_overview", "Cholera"),
 ("asthma symptoms", "disease_symptoms", "Asthma"),
 ("I have fever and headache", "symptom_followup", None),
 ("i have fever, rash and joint pain", "symptom_check", None),
 ("I have frequent urination, excessive thirst and weight loss", "symptom_check", "Diabetes"),
 ("i have yellow eyes and dark urine and fatigue", "symptom_check", "Hepatitis A (Jaundice)"),
 ("I have wheezing and shortness of breath and cough", "symptom_check", "Asthma"),
 ("I want to check my symptoms", "symptom_prompt", None),
 ("I have chest pain", "emergency", None), ("I can't breathe", "emergency", None),
 ("someone is unconscious", "emergency", None), ("I want to die", "emergency", None),
 ("is it true that hot water cures covid", "myth", None),
 ("do antibiotics work on cold and flu viruses", "myth", None),
 ("do dengue mosquitoes bite only at night", "myth", None),
 ("tell me a health myth", "myth", None),
 ("seasonal health alert", "seasonal", None), ("helpline numbers", "helpline", None),
 ("what is the capital of france", "unanswered", None), ("play some music", "unanswered", None),
]

def main():
    bot = HealthBot()
    ok_i = ok_d = tot_d = 0
    for q, intent, dis in CASES:
        r = bot.respond(q, new_state())
        good = r["intent"] == intent
        ok_i += good
        if dis:
            tot_d += 1; ok_d += (r["disease"] == dis)
        if not good or (dis and r["disease"] != dis):
            print(f"  MISS: {q!r} -> {r['intent']}/{r['disease']} (expected {intent}/{dis})")
    print(f"\nIntent accuracy : {ok_i}/{len(CASES)} = {ok_i/len(CASES):.0%}")
    print(f"Disease accuracy: {ok_d}/{tot_d} = {ok_d/tot_d:.0%}")

if __name__ == "__main__":
    main()
