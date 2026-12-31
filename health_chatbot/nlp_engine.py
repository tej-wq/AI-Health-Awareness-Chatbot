"""
NLP engine for the Health Awareness Chatbot.

Pipeline: emergency check -> follow-up handling -> myth detection (TF-IDF)
-> intent rules -> disease entity recognition (regex + fuzzy) -> symptom extraction
(lexicon + negation) -> symptom checker with follow-up questions -> TF-IDF fallback.
"""
import re, random, difflib, datetime
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import db
from symptom_lexicon import SYMPTOM_PATTERNS

DISCLAIMER = "\n\n_This is general health awareness information, not a medical diagnosis. Please consult a doctor._"

EMERGENCY_RE = re.compile(
    r"chest pain|heart attack|can'?t breathe|cannot breathe|unable to breathe|struggling to breathe|"
    r"unconscious|fainted|seizure|fits|(?<!heat )(?<!sun )(?<!heat)(?<!sun)\bstroke\b|(?:having|got|has|had|suffering from) (?:a )?(?:heat|sun) ?stroke|paralysis|heavy bleeding|vomiting blood|"
    r"poison|overdose|snake ?bite|severe allergic|not breathing")
SUICIDE_RE = re.compile(r"suicid|kill myself|end my life|want to die|don'?t want to live|hurt myself")

NEGATION_RE = re.compile(r"\b(no|not|without|never|dont|don't|nor)\b")
YES_RE = re.compile(r"(yes|yeah|yep|yup|y|haan|ha|sure|i do|yes i do|ok yes)[.! ]*")
NO_RE = re.compile(r"(no|nope|n|nahi|nah|i don'?t|no i don'?t|not really)[.! ]*")
GREET_RE = re.compile(r"^(hi+|hello+|hey+|good (morning|afternoon|evening)|namaste|namaskara|hola)\b")
THANKS_RE = re.compile(r"\b(thanks|thank you|thx|dhanyavad|dhanyavadagalu)\b")
BYE_RE = re.compile(r"^(bye|goodbye|see you|take care|good night)\b")
RESET_RE = re.compile(r"\b(start over|reset|clear symptoms|new check)\b")

ASPECTS = [
    ("prevention", re.compile(r"prevent|avoid|protect|precaution|safe from|stop (?:it|getting)|how to stay")),
    ("symptoms", re.compile(r"symptom|signs?\b|how do i know|what are the signs")),
    ("doctor", re.compile(r"doctor|hospital|treat|cure|medicine|medication|tablet|remedy")),
]
FIRST_PERSON_RE = re.compile(r"\b(i have|i am having|i'?m having|i feel|i am feeling|i'?m feeling|suffering|my [a-z ]+ (?:hurts?|pain)|since \w+ days?)\b")
CHECK_RE = re.compile(r"check (?:my )?symptoms?|symptom checker|not feeling well|feeling unwell|i am sick|i'?m sick|am i ill")
SEASON_RE = re.compile(r"season|this month|this time of year|alert|outbreak|monsoon|summer|winter")
HELPLINE_RE = re.compile(r"helpline|emergency number|ambulance|phone number|contact number")
MYTH_CUE_RE = re.compile(r"\b(myth|true|really|is it true|fact|rumou?r|only|always|cures?|causes?|can|works?)\b")

SEASON_BY_MONTH = {1: "winter", 2: "winter", 3: "summer", 4: "summer", 5: "summer",
                   6: "monsoon", 7: "monsoon", 8: "monsoon", 9: "monsoon", 10: "monsoon",
                   11: "winter", 12: "winter"}

HELPLINES = ("📞 **Important helpline numbers (India)**\n"
             "• 108: Emergency ambulance\n• 112: National emergency number\n"
             "• 104: Health information helpline (available in many states, incl. Karnataka)\n"
             "• 14416: Tele-MANAS, free 24x7 mental health support")


def new_state():
    return {"symptoms": [], "denied": [], "pending": None, "asked": 0}


class HealthBot:
    def __init__(self):
        self.load()

    # ------------------------------------------------------------------ data
    def load(self):
        rows = db.query("SELECT * FROM diseases")
        maps = db.query("SELECT m.disease_id AS did, s.name AS sname FROM disease_symptom_map m "
                        "JOIN symptoms s ON s.id = m.symptom_id")
        self.diseases = {r["name"]: r for r in rows}
        by_id = {r["id"]: r["name"] for r in rows}
        for r in rows:
            r["symptoms"] = set()
            r["alias_list"] = sorted({a.strip().lower() for a in (r["aliases"] or "").split(",") if a.strip()}
                                     | {r["name"].lower()}, key=len, reverse=True)
        for m in maps:
            self.diseases[by_id[m["did"]]]["symptoms"].add(m["sname"])

        self.alias_index = sorted(((a, r["name"]) for r in rows for a in r["alias_list"]),
                                  key=lambda x: len(x[0]), reverse=True)
        self.alias_re = {a: re.compile(r"\b" + re.escape(a) + r"\b") for a, _ in self.alias_index}
        self.fuzzy_words = [a for a, _ in self.alias_index if " " not in a and len(a) >= 5]
        self.alias_to_name = dict(self.alias_index)

        # TF-IDF over disease knowledge (fallback retrieval)
        self.names = list(self.diseases)
        corpus = [f"{n} {' '.join(self.diseases[n]['alias_list'])} {self.diseases[n]['description']} "
                  f"{' '.join(self.diseases[n]['symptoms'])} {self.diseases[n]['category']}" for n in self.names]
        self.d_vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.d_mat = self.d_vec.fit_transform(corpus)

        # TF-IDF over myths
        self.myths = db.query("SELECT * FROM myths")
        self.m_vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.m_mat = self.m_vec.fit_transform([m["myth"] for m in self.myths]) if self.myths else None

    # ---------------------------------------------------------- NLP helpers
    @staticmethod
    def clean(text):
        return re.sub(r"\s+", " ", text.lower().strip())

    def find_disease(self, text):
        for alias, name in self.alias_index:
            if self.alias_re[alias].search(text):
                return name
        for tok in re.findall(r"[a-z]{5,}", text):               # typo tolerance
            m = difflib.get_close_matches(tok, self.fuzzy_words, n=1, cutoff=0.8)
            if m:
                return self.alias_to_name[m[0]]
        return None

    @staticmethod
    def extract_symptoms(text):
        found = []
        for canon, pat in SYMPTOM_PATTERNS.items():
            for m in re.finditer(pat, text):
                if NEGATION_RE.search(text[max(0, m.start() - 15):m.start()]):
                    continue
                found.append(canon); break
        return found

    def detect_myth(self, text):
        if self.m_mat is None:
            return None
        sims = cosine_similarity(self.m_vec.transform([text]), self.m_mat)[0]
        i = int(sims.argmax())
        score = sims[i]
        if score >= 0.75 or (score >= 0.35 and MYTH_CUE_RE.search(text)):
            return self.myths[i]
        return None

    def tfidf_disease(self, text):
        sims = cosine_similarity(self.d_vec.transform([text]), self.d_mat)[0]
        i = int(sims.argmax())
        return (self.names[i], float(sims[i])) if sims[i] >= 0.18 else (None, float(sims[i]))

    # ---------------------------------------------------------- reply makers
    @staticmethod
    def _tips(d, n=None):
        tips = [t.strip() for t in d["prevention"].split("|")]
        return tips[:n] if n else tips

    def overview(self, d):
        return (f"**{d['name']}** ({d['category']})\n{d['description']}\n\n"
                f"**Common symptoms:** {', '.join(sorted(d['symptoms']))}\n\n"
                f"**Key prevention:** " + "; ".join(self._tips(d, 3)) + ".\n"
                f"_Source: {d['source']}_" + DISCLAIMER)

    def disease_reply(self, d, aspect):
        n = d["name"]
        if aspect == "prevention":
            body = f"**How to prevent {n}:**\n" + "\n".join("• " + t for t in self._tips(d))
        elif aspect == "symptoms":
            body = f"**Common symptoms of {n}:**\n" + "\n".join("• " + s.capitalize() for s in sorted(d["symptoms"]))
        elif aspect == "doctor":
            body = (f"**{n}: when to see a doctor**\n{d['when_to_see_doctor']}\n\n"
                    "Please do not self-medicate; a doctor can advise the right treatment.")
        else:
            body = self.overview(d)
            return body
        return body + f"\n_Source: {d['source']}_" + DISCLAIMER

    def disease_quick(self, n):
        return [(f"Prevention of {n}", f"prevention of {n}"), (f"Symptoms of {n}", f"symptoms of {n}"),
                (f"When to see a doctor", f"when to see a doctor for {n}")]

    def season_reply(self):
        season = SEASON_BY_MONTH[datetime.date.today().month]
        items = [d for d in self.diseases.values() if d["season"] == season]
        txt = f"🗓️ **Seasonal health alert ({season} season)**\nDiseases to watch out for right now:\n"
        for d in items:
            txt += f"• **{d['name']}**: {self._tips(d, 1)[0]}\n"
        return txt.strip() + DISCLAIMER, [(f"About {d['name']}", f"tell me about {d['name']}") for d in items[:3]]

    # -------------------------------------------------------- symptom checker
    def rank(self, state):
        syms, denied = set(state["symptoms"]), set(state["denied"])
        out = []
        for d in self.diseases.values():
            ov = syms & d["symptoms"]
            if not ov:
                continue
            score = len(ov) / len(syms) * 0.6 + len(ov) / len(d["symptoms"]) * 0.4 - 0.15 * len(denied & d["symptoms"])
            out.append((score, d, ov))
        out.sort(key=lambda x: -x[0])
        return out[:3]

    def symptom_flow(self, state):
        syms = state["symptoms"]
        ranked = self.rank(state)
        if not ranked:
            state.update(new_state())
            return ("I couldn't match those symptoms to a condition in my database. Please see a doctor "
                    "if you are unwell." + DISCLAIMER, "symptom_check", None, [])
        if len(syms) < 3 and state["asked"] < 3:
            seen = set(syms) | set(state["denied"])
            counts = {}
            for _, d, _ in ranked:
                for s in d["symptoms"] - seen:
                    counts[s] = counts.get(s, 0) + 1
            if counts:
                nxt = sorted(counts, key=lambda s: (-counts[s], s))[0]
                state["pending"], state["asked"] = nxt, state["asked"] + 1
                return (f"I've noted: {', '.join(syms)}.\nAre you also experiencing **{nxt}**?",
                        "symptom_followup", None, [("Yes", "yes"), ("No", "no")])
        txt = f"Based on what you told me ({', '.join(syms)}), these conditions are commonly linked to such symptoms:\n\n"
        for i, (_, d, ov) in enumerate(ranked, 1):
            txt += f"{i}. **{d['name']}**: matching symptoms: {', '.join(sorted(ov))}\n"
        top = ranked[0][1]
        txt += f"\nPlease get a proper check-up. Tests can confirm what it is.\n_{top['when_to_see_doctor']}_" + DISCLAIMER
        quick = [(f"About {top['name']}", f"tell me about {top['name']}"),
                 (f"Prevention of {top['name']}", f"prevention of {top['name']}"), ("Start over", "start over")]
        disease = top["name"]
        state.update(new_state())
        return txt, "symptom_check", disease, quick

    # ----------------------------------------------------------------- main
    def respond(self, message, state=None):
        """Returns dict(reply, intent, disease, quick_replies[(label,value)], emergency)."""
        state = state if state is not None else new_state()
        text = self.clean(message)

        def out(reply, intent, disease=None, quick=None, emergency=False):
            return {"reply": reply, "intent": intent, "disease": disease,
                    "quick_replies": quick or [], "emergency": emergency, "state": state}

        # 1. emergencies always come first
        if SUICIDE_RE.search(text):
            return out("💙 I'm really sorry you're feeling this way. You are not alone, and help is available right now.\n"
                       "Please call **Tele-MANAS 14416** (free, 24x7) or **112**, or reach out to someone you trust and "
                       "stay with them. If you are in immediate danger, call 108/112 now.", "emergency", emergency=True)
        if EMERGENCY_RE.search(text):
            return out("🚨 **This may be a medical emergency.**\nCall **108** (ambulance) or **112** immediately, or go to "
                       "the nearest hospital. Do not wait for online advice.\n"
                       "Keep the person calm and seated or lying down, and do not give food or water if they are unconscious.",
                       "emergency", emergency=True)

        if RESET_RE.search(text):
            state.update(new_state())
            return out("Okay, let's start fresh. Tell me your symptoms, for example: 'fever and headache'.", "reset")

        # 2. answer to a pending follow-up question
        if state.get("pending"):
            p = state["pending"]; state["pending"] = None
            if YES_RE.fullmatch(text):
                state["symptoms"].append(p)
                r = self.symptom_flow(state); return out(r[0], r[1], r[2], r[3])
            if NO_RE.fullmatch(text):
                state["denied"].append(p)
                r = self.symptom_flow(state); return out(r[0], r[1], r[2], r[3])

        # 3. myth buster
        myth = self.detect_myth(text)
        if myth:
            return out(f"🧠 **Myth check**\n❌ *Myth:* {myth['myth']}\n✅ *Fact:* {myth['fact']}\n_Source: {myth['source']}_",
                       "myth", quick=[("Another myth", "tell me a health myth")])
        if re.search(r"\bmyths?\b", text):
            m = random.choice(self.myths)
            return out(f"🧠 **Myth check**\n❌ *Myth:* {m['myth']}\n✅ *Fact:* {m['fact']}\n_Source: {m['source']}_",
                       "myth", quick=[("Another myth", "tell me a health myth")])

        # 4. small talk
        if GREET_RE.search(text):
            return out("Hello! 👋 I'm your AI Health Awareness Assistant. I can explain diseases, symptoms and prevention, "
                       "check your symptoms, bust health myths and share seasonal alerts. How can I help?", "greeting",
                       quick=[("Check my symptoms", "I want to check my symptoms"), ("Seasonal alerts", "seasonal health alert"),
                              ("Myth buster", "tell me a health myth"), ("Helpline numbers", "helpline numbers")])
        if THANKS_RE.search(text):
            return out("You're welcome! Stay healthy. 😊 Ask me anything else anytime.", "thanks")
        if BYE_RE.search(text):
            return out("Take care! Remember to see a doctor if you feel unwell. 👋", "bye")
        if HELPLINE_RE.search(text):
            return out(HELPLINES, "helpline")

        disease = self.find_disease(text)
        symptoms = self.extract_symptoms(text)
        aspect = next((a for a, rx in ASPECTS if rx.search(text)), None)

        # 5. explicit symptom-checker request
        if CHECK_RE.search(text) and not symptoms:
            return out("Sure. Please describe your symptoms in a sentence, for example: *'I have fever, headache and joint pain'*.",
                       "symptom_prompt")

        # 6. symptom checker (personal symptoms, or several symptoms and no specific question)
        if symptoms and (disease is None or FIRST_PERSON_RE.search(text)) and not (disease and aspect):
            for s in symptoms:
                if s not in state["symptoms"]:
                    state["symptoms"].append(s)
            r = self.symptom_flow(state); return out(r[0], r[1], r[2], r[3])

        # 7. disease question
        if disease:
            d = self.diseases[disease]
            return out(self.disease_reply(d, aspect), f"disease_{aspect or 'overview'}", disease, self.disease_quick(disease))

        # 8. seasonal alerts
        if SEASON_RE.search(text):
            txt, quick = self.season_reply(); return out(txt, "seasonal", quick=quick)

        # 9. TF-IDF semantic fallback
        name, score = self.tfidf_disease(text)
        if name:
            d = self.diseases[name]
            return out(f"I think you're asking about **{name}**:\n\n" + self.disease_reply(d, aspect),
                       "fallback_tfidf", name, self.disease_quick(name))

        return out("I'm sorry, I couldn't understand that. 🤔 Try asking things like:\n• *What are the symptoms of dengue?*\n"
                   "• *How to prevent malaria?*\n• *I have fever and headache*\n• *Seasonal health alert*",
                   "unanswered", quick=[("Check my symptoms", "I want to check my symptoms"),
                                        ("Seasonal alerts", "seasonal health alert")])
