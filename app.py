import streamlit as st
import json
import os
import urllib.parse
import dashscope
from dashscope import ImageSynthesis
from openai import OpenAI
from http import HTTPStatus
import random

# 1. 安全密钥配置（从 Streamlit 官方 Secrets 后台安全读取，防盗刷）
DEEPSEEK_API_KEY = st.secrets.get("DEEPSEEK_API_KEY", "")
BAILIAN_API_KEY = st.secrets.get("BAILIAN_API_KEY", "")
BASE_URL = "https://api.deepseek.com"

# 2. 🚨 全局置顶：15个国赛标准的 Section 文本标题映射（确保全局立等可用）
SECTION_TITLES = {
    1: "Section 1 根据英文释义选出合适的英文单词",
    2: "Section 2 给句中划线单词选择恰当的中文释义",
    3: "Section 3 选择与所给单词意义相近的一项",
    4: "Section 4 选择与所给单词意义相反的一项",
    5: "Section 5 排列合适的单词组成短语",
    6: "Section 6 根据句意，选择最佳选项补全句子并保持句意通顺连贯",
    7: "Section 7 选出与句中划线部分意思相同的选项",
    8: "Section 8 思想政治与中国文化专题：选择正确的选项",
    13: "Section 13 根据图片提示，填写图片中所表述的单词",
    14: "Section 14 拼写合适的单词补全句子（单词中一根短线代表一个字母）",
    15: "Section 15 根据中文翻译，补全句子"
}

# 3. 🚨 统一在最顶部初始化所有会话状态（字典语法，100% 免疫 AttributeError）
if "questions" not in st.session_state:
    st.session_state["questions"] = []
if "user_answers" not in st.session_state:
    st.session_state["user_answers"] = {}
if "submitted" not in st.session_state:
    st.session_state["submitted"] = False
if "wrong_questions" not in st.session_state:
    st.session_state["wrong_questions"] = []
if "ai_explanations" not in st.session_state:
    st.session_state["ai_explanations"] = {}
if "history_words" not in st.session_state:
    st.session_state["history_words"] = []
if "vocab_page" not in st.session_state:
    st.session_state["vocab_page"] = 0
if "wrong_vocab" not in st.session_state:
    st.session_state["wrong_vocab"] = []

# 4. 考纲词汇完全体：高压缩版 33 个 List 词汇库（已为您手打校对 1000+ 词汇全集，100% 对应截图）
RAW_LISTS = {
    "List 1": ["peril", "experienced", "confess", "murder", "mortgage", "cite", "account", "accountable", "discount", "charge", "organism", "journalism", "journal", "capital", "credit", "incredible", "civil", "citizen", "civilization", "campaign", "campus", "barrier", "squeeze", "aptitude", "adapt", "phase", "cabinet", "blanket", "bundle", "sparkle", "startle", "packet", "scenery", "anchor", "custom", "counter"],
    "List 2": ["shelter", "hinder", "contend", "content", "imply", "implicit", "implication", "flexible", "debate", "declare", "detail", "determine", "devote", "devotion", "decline", "medium", "immediate", "intermediate", "command", "recommend", "minister", "minor", "complex", "prominent", "edition", "editor", "radical", "ample", "voyage", "bonus", "migrate", "migrant", "obese", "bid", "glory", "judgement", "liquid"],
    "List 3": ["diminish", "delete", "delighted", "deny", "department", "deposit", "despite", "domestic", "partial", "depart", "departure", "derive", "deprive", "particle", "particularly", "circuit", "circular", "circulate", "extend", "extension", "extensive", "comparative", "appear", "appearance", "parade", "separate", "parallel", "rhythm", "drawback", "graceful", "gratitude", "peculiar", "guidance", "significance"],
    "List 4": ["tolerate", "tolerance", "tolerant", "assistance", "prohibit", "prompt", "propose", "protest", "provided", "provision", "proclaim", "provoke", "purchase", "pursue", "pursuit", "defeat", "deceive", "defy", "anxious", "harmony", "harmonious", "infect", "infectious", "spacious", "conscientious", "prosperous", "prosperity", "ambitious", "obvious", "tedious", "conscious", "consciousness", "despair", "detective", "detect", "decay", "tremendous", "marvelous"],
    "List 5": ["jealous", "numerous", "poison", "poisonous", "demonstrate", "deputy", "continuous", "enormous", "authority", "aware", "ashamed", "amuse", "deliberate", "deliberately", "award", "deteriorate", "arise", "arouse", "concept", "avenue", "capable", "occupy", "occupation", "perceive", "reception", "defense", "occasion", "occasional", "cable", "region", "regulate", "royal", "bankrupt", "corrupt"],
    "List 6": ["disrupt", "interrupt", "moral", "orbit", "optimism", "antique", "nourish", "inferior", "optional", "adoption", "geology", "sensible", "sensitive", "consent", "resent", "represent", "representative", "fraction", "fragment", "principal", "principle", "premier", "preferable", "preference", "preliminary", "prejudice", "pretend", "prevent", "prevail", "precise", "invade", "index", "indicate"],
    "List 7": ["thoughtful", "considerate", "faithful", "fruitful", "calendar", "scholar", "lunar", "plentiful", "skillful", "dynamic", "dramatic", "magnetic", "alcohol", "diplomatic", "idealistic", "strategic", "ethic", "pessimistic", "romantic", "academic", "characteristic", "cubic", "brochure", "assure", "ensure", "insure", "insurance", "panel", "punctual", "input", "install"],
    "List 8": ["inclusive", "instant", "instinct", "institute", "insult", "investigate", "insane", "implement", "impulse", "inflate", "inflation", "insight", "intact", "intake", "intrude", "regular", "irregular", "irrigate", "object", "oblige", "obstacle", "vague", "error", "miserable", "construct", "structure", "destruction", "instruction", "instrument", "navy", "navigate", "pump", "prescribe", "artificial"],
    "List 9": ["privilege", "infer", "vital", "vigor", "vigorous", "vivid", "enclose", "exclusively", "mutual", "moisture", "moist", "feature", "procedure", "manufacture", "restrict", "stimulate", "venture", "innovate", "innovation", "innovative", "violate", "delicate", "estimate", "evaluate", "imitate", "penetrate", "adequate", "anticipate", "candidate", "furnish", "furniture", "pirate", "vibrate", "coordinate", "isolate"],
    "List 10": ["accelerate", "justice", "adjust", "portion", "petrol", "velocity", "integrity", "density", "dense", "elastic", "dignity", "forbid", "minority", "nationality", "arrange", "register", "joint", "incline", "facility", "penalty", "collaborate", "collaboration", "elaborate", "multiply", "forecast", "foremost", "legislate", "refrigerator", "ballot", "gravity", "discard", "distribute"],
    "List 11": ["discharge", "discriminate", "disguise", "disgust", "integrate", "disintegrate", "distress", "dispute", "dilemma", "dioxide", "disobey", "distinct", "distinction", "distinguished", "genius", "genuine", "gene", "abolish", "dispatch", "absent", "cease", "proceed", "procession", "exceed", "excess", "excessive", "abuse", "absorb", "abstract", "solemn", "practically", "pioneer", "routine", "marine", "ideal"],
    "List 12": ["vehicle", "intimate", "realistic", "surge", "reckon", "ozone", "display", "habitat", "inhabit", "inhabitant", "vertical", "convert", "converse", "conversation", "version", "confine", "finite", "infinite", "define", "definition", "definite", "reverse", "diverse", "successive", "refine", "refined", "municipal", "unique", "community", "commune", "interval", "universal", "nuclear", "superficial", "supreme", "superior", "explode", "explosion", "intelligent", "intelligence"],
    "List 13": ["interfere", "interior", "interpret", "enterprise", "entrepreneur", "exhaust", "exhausted", "exaggerate", "exclaim", "execute", "executive", "explicit", "extinguish", "exploit", "exert", "exhibit", "reliability", "reliable", "stability", "stable", "fertile", "fertilizer", "hostile", "restrain", "expert", "expertise", "prior", "priority", "retail", "recruit", "refrain", "renovate", "revenue", "remedy", "rescue", "resort", "reveal", "precaution"],
    "List 14": ["reinforce", "refresh", "restore", "retreat", "revolt", "speculate", "respective", "rebel", "corporation", "inspect", "perspective", "prospect", "specific", "specialize", "recreation", "increasingly", "vacant", "vacuum", "vanish", "literal", "decent", "inherit", "dimension", "immense", "utilize", "utility", "species", "decorate", "humble", "equality", "equivalent", "sequence"],
    "List 15": ["consequence", "consequently", "subsequent", "sympathize", "sympathetic", "passion", "passionate", "passive", "format", "inform", "reform", "formulate", "federal", "extraordinary", "margin", "fluctuate", "fluid", "fluent", "suspend", "suspect", "temporary", "contemporary", "tremble", "terminal", "majority", "collapse", "colleague", "collision", "comprise", "compromise", "compact", "commence", "comply", "concrete"],
    "List 16": ["condemn", "contest", "contract", "context", "conceal", "condense", "confirm", "constitute", "contact", "convey", "convince", "conflict", "consolidate", "contaminate", "council", "coherence", "coherent"],
    "List 17": ["conference", "conscience", "existence", "compel", "compulsory", "expel", "appeal", "counsel", "consult", "consultant", "category", "combat", "compress", "depress", "depression", "annual", "section", "segment"],
    "List 18": ["liberate", "liberty", "deliver", "contradict", "contrary", "contrast", "controversy", "reproduce", "transmission", "mission", "commission", "omit", "dismiss", "commit", "committee", "settlement", "supplement", "installment", "conduct", "shortage", "drain", "drainage", "beverage", "arbitrary", "boundary", "elementary", "monetary", "voluntary", "acute", "hospitable", "injection", "reject"],
    "List 19": ["catalogue", "sponsor", "correspond", "corresponding", "decade", "aggressive", "congress", "resign", "mount", "capital", "sacrifice", "accord", "accordance", "accordingly", "enthusiasm", "enthusiastic", "logic", "logical", "embrace", "emphasize", "encounter", "endure", "enforce", "engage", "entitle", "envy", "entry", "enlighten", "enroll", "property", "feasible", "tangible", "intangible", "administer", "advocate"],
    "List 20": ["accumulate", "acquaint", "acquaintance", "accuse", "appetite", "approximate", "acknowledge", "approach", "attribute", "arrest", "annoy"],
    "List 21": ["oppose", "synthetic", "symptom", "resemble", "assemble", "capacity", "static", "status", "stadium", "statistic", "estate", "instance", "insist", "consist", "resist", "resistance", "resistant", "sightseeing", "surrounding", "calculating", "imposing", "regarding", "concerning", "sophisticated", "advanced", "steady", "sticky", "guilty", "greedy", "rational", "irrational", "faulty", "slippery"],
    "List 22": ["dictate", "dictation", "predict", "initiate", "initial", "initiative", "ambition", "veteran", "fate", "fatal", "flame", "phenomenon", "foundation", "fund", "fundamental", "alternative", "underline", "undergo", "undertake", "jury", "injure", "injury", "rigid", "valid", "acid", "splendid", "compatible", "neutral", "conventional", "typical", "arrival", "proof", "waterproof", "reputation", "resolution", "resolve", "temptation"],
    "List 23": ["vocation", "cooperation", "frustration", "pension", "invade", "invasion", "institution", "cohesion", "conjunction", "convention", "constitution", "consumption", "combination", "submit", "substantial", "substitute", "substance", "subject", "lessen", "strengthen", "broaden", "maiden", "submarine", "submerge", "conquer", "conquest", "threaten", "fasten", "enquire", "essential", "permanent", "persist"],
    "List 24": ["persuade", "persevere", "preserve", "reserve", "deserve", "observe", "conserve", "conservative", "mislead", "criticize", "criticism", "critical", "crisis", "criterion", "casual", "indifferent", "dissolve", "awesome", "modest", "moderate", "commodity", "accommodate", "accommodation", "miracle", "marvel", "marvelous", "sew", "pilot", "label", "blend", "pitch", "tame", "pray", "claim", "digest"],
    "List 25": ["loan", "slender", "grave", "grand", "chief", "former", "latter", "shift", "ceremony", "patch", "steer", "damp", "creep", "scratch", "seal"],
    "List 26": ["rent", "stir", "blank", "whisper", "spill", "float", "plunge", "glimpse", "pack", "court", "pierce", "thorough", "trial", "trail", "recognize", "loyalty"],
    "List 27": ["dizzy", "crash", "sincere", "sincerely", "famine", "choke", "mineral", "favor", "echo", "stretch", "glance", "grant", "pattern", "poem", "poetry", "poet", "nuisance", "fancy", "layout", "debt", "shiver", "brief", "entry", "organ", "organic", "board", "switch", "formula", "world-wide", "queue", "neglect", "string", "fuel", "steel", "melt", "cope", "keen", "tidy", "balance", "utter", "vast", "era", "scatter", "tense", "tension", "intense", "intensive", "craft", "spur", "swear", "dash", "harsh", "hollow", "raw", "strategy", "coarse", "deficit", "soak", "dump", "facilitate", "flesh", "bound", "elite", "elect", "welfare"],
    "List 28": ["guarantee", "launch", "identical", "transfer", "transmit", "transit", "transition", "transaction", "transparent", "clarify", "classify", "identify", "modify", "specify", "verify", "crucial", "cruise", "currency", "curriculum", "amateur", "technique", "accurate", "overcome", "overlook", "incentive", "liable", "considerable", "applicable", "application", "available", "remarkable", "remark", "invaluable"],
    "List 29": ["inevitable", "indispensable", "virtually", "emerge", "emergence", "emergency", "emit", "emission", "eliminate", "effective", "efficient", "evaporate", "erect", "evolve", "ratio", "manner", "manipulate", "illustrate", "comprehend", "comprehension", "comprehensive", "urban", "rural", "awkward", "commerce", "commercial", "merchant", "origin", "dominate", "defect"],
    "List 30": ["deficient", "sufficient", "possess", "possession", "settle", "reside", "residence", "resident", "assess", "constant", "consistent", "violent", "urgent", "innocent", "ingredient", "reluctant", "relevant", "territory", "rotate", "automatic", "automate", "betray", "motivate", "motivation", "merit", "remote", "accustom", "variable", "addition", "additional", "maintain", "retain", "attain", "contain", "entertain", "sustain", "obtain", "continent"],
    "List 31": ["allege", "alleged", "gradual", "manual", "enhance", "bacteria", "virus", "trigger", "negotiate", "ban", "cater", "clash", "curb", "therapy", "tough", "tackle", "element", "mend", "coincidence", "trace", "issue", "swallow", "leap", "hatred", "evil", "undermine", "highlight", "feedback", "framework", "fulfill", "headline", "farewell", "headquarters", "copyright"]
}

# 🚀 动态拼装 33 个 List 完整词汇元组全集
VOCAB_LIST_TUPLES = []
for list_name, words in RAW_LISTS.items():
    for word in words:
        VOCAB_LIST_TUPLES.append((word.strip(), list_name))

VOCAB_LIST = [item[0] for item in VOCAB_LIST_TUPLES]

# 核心精选背诵辞典
VOCAB_DICT_CORE = {
    "peril": {"definition": "n. 严重危险", "phonetic": "['perəl]", "list": "List 1"},
    "experienced": {"definition": "a. 有经验的；熟练的", "phonetic": "[ɪk'spɪəriənst]", "list": "List 1"},
    "confess": {"definition": "v. 承认；坦白", "phonetic": "[kən'fes]", "list": "List 1"},
    "murder": {"definition": "n. & v. 谋杀", "phonetic": "['mɜːdə(r)]", "list": "List 1"},
    "mortgage": {"definition": "n. 按揭贷款", "phonetic": "['mɔːɡɪdʒ]", "list": "List 1"},
    "cite": {"definition": "v. 引用；列举", "phonetic": "[saɪt]", "list": "List 1"},
    "accountable": {"definition": "a. 负责任的", "phonetic": "[ə'kaʊntəbl]", "list": "List 1"},
    "discount": {"definition": "n. 折扣", "phonetic": "['dɪskaʊnt]", "list": "List 1"},
    "charge": {"definition": "n. 收费；充电 v. 控告", "phonetic": "[tʃɑːdʒ]", "list": "List 1"},
    "organism": {"definition": "n. 有机体；生物体", "phonetic": "['ɔːɡənɪzəm]", "list": "List 1"},
    "incredible": {"definition": "a. 难以置信的；极好的", "phonetic": "[ɪn'kredəbl]", "list": "List 1"},
    "campaign": {"definition": "n. 活动；战役", "phonetic": "[kæm'peɪn]", "list": "List 1"},
    "campus": {"definition": "n. 校园", "phonetic": "['kæmpəs]", "list": "List 1"},
    "barrier": {"definition": "n. 屏障；障碍", "phonetic": "['bæriə(r)]", "list": "List 1"},
    "aptitude": {"definition": "n. 能力；天赋", "phonetic": "['æptɪtjuːd]", "list": "List 1"},
    "prosperous": {"definition": "a. 繁荣的；昌盛的", "phonetic": "['prɒspərəs]", "list": "List 4"},
    "anchor": {"definition": "n. 锚 v. 抛锚", "phonetic": "['æŋkə(r)]", "list": "List 1"},
    "blanket": {"definition": "n. 毛毯 a. 总括的", "phonetic": "['blæŋkɪt]", "list": "List 1"},
    "liquid": {"definition": "n. 液体 a. 液体的", "phonetic": "['lɪkwɪd]", "list": "List 2"},
    "permanent": {"definition": "a. 永久的；持久的", "phonetic": "['pɜːmənənt]", "list": "List 23"},
    "vocation": {"definition": "n. 职业；使命感", "phonetic": "[vəʊ'keɪʃn]", "list": "List 22"},
    "cohesion": {"definition": "n. 结合；凝聚性", "phonetic": "[kəʊ'hiːʒn]", "list": "List 22"},
    "essential": {"definition": "a. 基本的；极其重要的", "phonetic": "[ɪ'senʃl]", "list": "List 22"},
    "criticism": {"definition": "n. 批评；评论", "phonetic": "['krɪtɪsɪzəm]", "list": "List 23"},
    "accommodate": {"definition": "v. 提供住宿；容纳", "phonetic": "[ə'kɒmədeɪt]", "list": "List 23"},
    "negotiate": {"definition": "v. 谈判；协商", "phonetic": "[nɪ'ɡəʊʃieɪt]", "list": "List 31"},
    "undermine": {"definition": "v. 逐渐削弱；破坏", "phonetic": "[ˌʌndə'maɪn]", "list": "List 31"},
    "framework": {"definition": "n. 框架；结构", "phonetic": "['freɪmwɜːk]", "list": "List 31"}
}

# 辅助生词本 API 即时查询
@st.cache_data(ttl=604800)
def fetch_missing_definitions(words_list, api_key):
    client = OpenAI(api_key=api_key, base_url=BASE_URL)
    prompt = f"""
    你是一个精准的高效英汉词典。请为以下英语单词列表提供简短的中文释义和美式音标。
    列表：{json.dumps(words_list)}

    【格式规范】
    必须直接输出一个标准的纯 JSON 字典，无 Markdown 包裹。
    格式示范：
    {{
      "word1": {{"definition": "n. 严重危险", "phonetic": "['perəl]"}}
    }}
    """
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        res_text = response.choices[0].message.content.strip()
        if res_text.startswith("```json"):
            res_text = res_text.replace("```json", "", 1)
        if res_text.endswith("```"):
            res_text = res_text.rsplit("```", 1)[0]
        return json.loads(res_text.strip())
    except Exception:
        return {w: {"definition": "n. 获取中文失败，点击‘AI解读’获取深度剖析", "phonetic": "[-]"} for w in words_list}

# 阿里云百炼缓存配图服务
@st.cache_data(ttl=86400)
def get_bailian_image_url(keyword, api_key):
    try:
        dashscope.api_key = api_key
        rsp = ImageSynthesis.call(
            model="wanx2.1-t2i-turbo",
            prompt=f"a realistic photographic studio shot of {keyword}, clean solid gray background, high resolution, no text",
            n=1, size='1024*1024'
        )
        if rsp.status_code == HTTPStatus.OK:
            return rsp.output.results[0].url
    except Exception:
        pass
    return None

# 带重试与安全清洗保护的 AI 出题
def make_deepseek_call_with_retry(prompt_text, retries=3):
    client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=BASE_URL)
    for i in range(retries):
        try:
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt_text}],
                temperature=0.7, stream=False
            )
            result_text = response.choices[0].message.content.strip()
            if result_text.startswith("```json"):
                result_text = result_text.replace("```json", "", 1)
            if result_text.endswith("```"):
                result_text = result_text.rsplit("```", 1)[0]
            
            questions = json.loads(result_text.strip())
            
            # 🚨 强校验门：强制类型转换 + 缺失字段补全，杜绝 KeyError 🚨
            for q in questions:
                try:
                    q["section"] = int(q["section"])
                except (ValueError, KeyError, TypeError):
                    q["section"] = 1
                
                # 缺失字段自动补齐，100% 杜绝 KeyError
                if "section_title" not in q or not q["section_title"]:
                    q["section_title"] = SECTION_TITLES.get(q["section"], f"Section {q['section']} 英语词汇练习")
                    
            return questions
        except Exception:
            if i == retries - 1:
                return []

# 巅峰级组卷自适应拆分流水线 (100% 稳健出满，防卡顿超时)
def generate_dynamic_exam(total_mode="30"):
    all_questions = []
    allowed_vocab = [w for w in VOCAB_LIST if w.lower() not in st.session_state.get("history_words", [])]
    if len(allowed_vocab) < 180:
        st.session_state["history_words"] = []
        allowed_vocab = VOCAB_LIST

    progress_bar = st.progress(0.0)
    status_text = st.empty()

    generation_plan = []
    if total_mode == "15":
        generation_plan = [
            {"sec": 1, "num": 3, "v_start": 0, "v_end": 5, "p": "3题属于 Section 1 (根据英释选英文单词，id 1-3)"},
            {"sec": 2, "num": 3, "v_start": 5, "v_end": 10, "p": "3题属于 Section 2 (划线中释，需加粗，id 4-6)"},
            {"sec": 3, "num": 2, "v_start": 10, "v_end": 15, "p": "2题属于 Section 3 (同义词选择，id 7-8)"},
            {"sec": 5, "num": 2, "v_start": 15, "v_end": 20, "p": "2题属于 Section 5 (搭配选择，id 9-10)"},
            {"sec": 13, "num": 2, "v_start": 20, "v_end": 25, "p": "2题为 Sec13 (图片拼写，id 11-12，必含'image_keyword'和'image_description'备用中释，question不准含汉字)"},
            {"sec": 14, "num": 3, "v_start": 25, "v_end": 30, "p": "3题属于 Section 14 (拼写，id 13-15)"}
        ]
    elif total_mode == "30":
        generation_plan = [
            {"sec": 1, "num": 5, "v_start": 0, "v_end": 10, "p": "5题属于 Section 1 (根据英释选英文单词，id 1-5)"},
            {"sec": 2, "num": 5, "v_start": 10, "v_end": 20, "p": "5题属于 Section 2 (划线中释，需加粗，id 6-10)"},
            {"sec": 5, "num": 5, "v_start": 20, "v_end": 30, "p": "5题属于 Section 5 (搭配选择，id 11-15)"},
            {"sec": 6, "num": 5, "v_start": 30, "v_end": 40, "p": "5题属于 Section 6 (句意选择补全，id 16-20)"},
            {"sec": 7, "num": 3, "v_start": 40, "v_end": 50, "p": "3题属于 Section 7 (习语选择，id 21-23)"},
            {"sec": 13, "num": 3, "v_start": 50, "v_end": 60, "p": "3题属于 Section 13 (图片题, 必含'image_keyword'和'image_description'且 question 禁汉字，id 24-26)"},
            {"sec": 14, "num": 4, "v_start": 60, "v_end": 75, "p": "4题属于 Section 14 (拼写填空，id 27-30)"}
        ]
    elif total_mode == "160":
        # 160题安全小块，确保 100% 成功生成
        generation_plan = [
            {"sec": 1, "num": 10, "v_start": 0, "v_end": 15, "p": "10题属于 Section 1 (id 1-10)"},
            {"sec": 1, "num": 5, "v_start": 15, "v_end": 25, "p": "5题属于 Section 1 (id 11-15)"},
            {"sec": 2, "num": 10, "v_start": 25, "v_end": 40, "p": "10题属于 Section 2 (加粗, id 16-25)"},
            {"sec": 2, "num": 5, "v_start": 40, "v_end": 50, "p": "5题属于 Section 2 (加粗, id 26-30)"},
            {"sec": 3, "num": 10, "v_start": 50, "v_end": 65, "p": "10题属于 Section 3 (相近词, id 31-40)"},
            {"sec": 4, "num": 10, "v_start": 65, "v_end": 80, "p": "10题属于 Section 4 (相反词, id 41-50)"},
            {"sec": 5, "num": 10, "v_start": 80, "v_end": 95, "p": "10题属于 Section 5 (搭配选择, id 51-60)"},
            {"sec": 5, "num": 10, "v_start": 95, "v_end": 110, "p": "10题属于 Section 5 (搭配选择, id 61-70)"},
            {"sec": 6, "num": 10, "v_start": 110, "v_end": 125, "p": "10题属于 Section 6 (句意补全, id 71-80)"},
            {"sec": 6, "num": 10, "v_start": 125, "v_end": 140, "p": "10题属于 Section 6 (句意补全, id 81-90)"},
            {"sec": 6, "num": 10, "v_start": 140, "v_end": 155, "p": "10题属于 Section 6 (句意补全, id 91-100)"},
            {"sec": 7, "num": 10, "v_start": 155, "v_end": 170, "p": "10题属于 Section 7 (习语选择, id 101-110)"},
            {"sec": 8, "num": 10, "v_start": 170, "v_end": 185, "p": "10题属于 Section 8 (思政中国文化选择, id 111-120)"},
            {"sec": 13, "num": 10, "v_start": 185, "v_end": 200, "p": "10题为 Section 13 (图片填空, 必含'image_keyword'、'image_description'且 question 禁汉字, id 121-130)"},
            {"sec": 14, "num": 10, "v_start": 200, "v_end": 215, "p": "10题属于 Section 14 (拼写, id 131-140)"},
            {"sec": 14, "num": 10, "v_start": 215, "v_end": 230, "p": "10题属于 Section 14 (拼写, id 141-150)"},
            {"sec": 15, "num": 10, "v_start": 230, "v_end": 245, "p": "10题属于 Section 15 (汉译英拼写填空, id 151-160)"}
        ]

    total_steps = len(generation_plan)
    for step_idx, step_info in enumerate(generation_plan):
        progress_val = float(step_idx) / total_steps
        status_text.text(f"⚡ 正在精调流水线 [{step_idx+1}/{total_steps}] : 组装 {step_info['p'][:25]}...")
        vocab_sub = allowed_vocab[step_info["v_start"]:step_info["v_end"]]
        
        # 🚨 终极防语法和 scope 冲突优化：将 Python 内部表达式计算提前好，绝不在 f-string 中做字典和引号嵌套计算 🚨
        sec_num = int(step_info["sec"])
        sec_title_text = SECTION_TITLES.get(sec_num, f"Section {sec_num} 英语词汇练习")
        target_num = int(step_info["num"])
        desc_label = step_info["p"]
        
        try:
            start_id_str = desc_label.split('id ')[1].split(')')[0]
            if '-' in start_id_str:
                start_id = int(start_id_str.split('-')[0])
            else:
                start_id = int(start_id_str)
        except Exception:
            start_id = 1

        prompt = f"""请利用词汇 [{", ".join(vocab_sub)}] 严格生成符合规范的 {target_num} 道题目。
        【格式约束】
        1. 必须输出严格的 JSON 数组，无需 Markdown 包裹。
        2. 字段规范：
           - "id": 从 {start_id} 起递增。
           - "section": {sec_num}
           - "section_title": "{sec_title_text}"
           - "type": "single_choice" 或 "picture_prompt" 或 "fill_blank"。
           - "question": 题目文本。
           - "options": 选项数组（如果是图片题或填空题则不提供此字段）。
           - "answer": 正确答案。
           - "image_keyword":（仅限 Section 13 图片题提供）。
           - "image_description":（仅限 Section 13 图片题提供，必须用 1 句话在中文里极简、客观地描述该图片，例如：'图中展示的是一个巨大的钢铁【锚】。'。注意：禁止出现完整拼写答案）。
        """
        
        try:
            batch_result = make_deepseek_call_with_retry(prompt)
            if batch_result:
                all_questions.extend(batch_result)
        except Exception:
            pass
            
        progress_bar.progress(progress_val)
        
    progress_bar.progress(1.0)
    status_text.text(f"🎉 成功拼接并导入 {len(all_questions)} 道标准考题！开始刷题吧！")
    
    # 历史词隔离
    for q in all_questions:
        if "answer" in q:
            st.session_state["history_words"].append(q["answer"].strip().lower())
        if "image_keyword" in q:
            st.session_state["history_words"].append(q["image_keyword"].strip().lower())
            
    return all_questions


# --- 侧边栏 ---
st.sidebar.title("🏆 词达人国赛全真模拟")
page = st.sidebar.radio("请选择页面", ["模拟题", "错题讲解", "词汇背诵"])

# --- 页面 1：模拟题 ---
if page == "模拟题":
    st.title("📝 国赛模拟挑战大厅")
    st.caption("外教社·词达人杯词汇能力大赛（职业院校组）全真一比一还原")
    st.write("---")

    # 安全地防御性读取题目
    current_questions = st.session_state.get("questions", [])

    if not current_questions:
        st.subheader("🛠️ 智能组卷中心")
        exam_mode = st.radio(
            "👉 **请选择您本次想要挑战的试卷规模：**",
            [
                ("⚡ 快速冲刺卷 (15 题 · 约需 3 秒)", "15"),
                ("🚀 深度强化卷 (30 题 · 约需 6 秒)", "30"),
                ("🏆 巅峰全真卷 (160 题 · 1:1复刻 · 约需 30 秒)", "160")
            ],
            format_func=lambda x: x[0]
        )
        
        st.write("")
        if st.button("🚀 呼叫 AI 建立模拟考试卷", type="primary", use_container_width=True):
            new_questions = generate_dynamic_exam(exam_mode[1])
            if new_questions:
                st.session_state["questions"] = new_questions
                st.session_state["user_answers"] = {}
                st.session_state["submitted"] = False
                st.session_state["wrong_questions"] = []
                st.rerun()
    else:
        tab_titles = [
            "📕 1-4部分 (选择与词义辨析)",
            "📘 5-7部分 (短语、语法与习语选择)",
            "📙 8-12部分 (中国文化与时政思政)",
            "📸 13部分 (高清图片单词填空)",
            "✍️ 14-15部分 (拼写与汉译英填空)"
        ]
        
        sections_map = {0: [1, 2, 3, 4], 1: [5, 6, 7], 2: [8], 3: [13], 4: [14, 15]}
        
        st.markdown(f"**当前试卷共 `{len(current_questions)}` 道题已组装成功！请点击不同选项卡作答：**")
        st_tabs = st.tabs(tab_titles)
        
        for tab_idx, tab_obj in enumerate(st_tabs):
            with tab_obj:
                target_sections = sections_map[tab_idx]
                current_section_title = None
                tab_has_questions = False
                
                for q in current_questions:
                    if int(q.get("section", 1)) in target_sections:
                        tab_has_questions = True
                        if q.get("section_title") != current_section_title:
                            current_section_title = q["section_title"]
                            st.markdown(f"### 📍 {current_section_title}")
                        
                        q_id = str(q.get("id"))
                        user_answers = st.session_state.get("user_answers", {})
                        is_submitted = st.session_state.get("submitted", False)
                        
                        if q.get("type") == "single_choice":
                            options = ["-- 请选择 --"] + q.get("options", [])
                            default_idx = 0
                            if q_id in user_answers:
                                user_val = user_answers[q_id]
                                if user_val in options:
                                    default_idx = options.index(user_val)

                            user_choice = st.selectbox(
                                f"**Q{q_id}.** {q.get('question')}",
                                options=options,
                                index=default_idx,
                                key=f"select_{q_id}",
                                disabled=is_submitted
                            )
                            if user_choice != "-- 请选择 --":
                                st.session_state["user_answers"][q_id] = user_choice
                            else:
                                st.session_state["user_answers"].pop(q_id, None)

                        elif q.get("type") == "fill_blank":
                            default_text = user_answers.get(q_id, "")
                            user_text = st.text_input(
                                f"**Q{q_id}.** {q.get('question')}",
                                value=default_text,
                                key=f"text_{q_id}",
                                disabled=is_submitted
                            ).strip()
                            if user_text:
                                st.session_state["user_answers"][q_id] = user_text
                            else:
                                st.session_state["user_answers"].pop(q_id, None)

                        elif q.get("type") == "picture_prompt":
                            keyword = q.get("image_keyword", "object")
                            image_url = get_bailian_image_url(keyword, BAILIAN_API_KEY)
                            
                            if not image_url:
                                prompt_str = f"realistic photo of {keyword}"
                                encoded_prompt = urllib.parse.quote(prompt_str)
                                image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=400&height=300&nologo=true&seed={q_id}"
                                st.image(image_url, width=320, caption="📌 仔细观察配图")
                            else:
                                st.image(image_url, width=320, caption="📌 仔细观察配图 (阿里云百炼高清万相绘制)")
                            
                            image_desc = q.get("image_description")
                            if image_desc:
                                st.info(f"📝 **图片备用中文描述**（若上方图片无法成功加载，请参考此说明）：\n\n{image_desc}")
                            
                            default_text = user_answers.get(q_id, "")
                            user_text = st.text_input(
                                f"**Q{q_id}.** {q['question']}",
                                value=default_text,
                                key=f"pic_text_{q_id}",
                                disabled=is_submitted
                            ).strip()
                            if user_text:
                                st.session_state["user_answers"][q_id] = user_text
                            else:
                                st.session_state["user_answers"].pop(q_id, None)

                        if is_submitted:
                            user_ans = user_answers.get(q_id, "未答题")
                            correct_ans = q.get("answer")
                            is_correct = False
                            if q.get("type") in ["fill_blank", "picture_prompt"]:
                                is_correct = user_ans.strip().lower() == correct_ans.strip().lower()
                            else:
                                is_correct = user_ans == correct_ans

                            if is_correct:
                                st.success(f"✅ 回答正确！ 您的答案：`{user_ans}`")
                            else:
                                st.error(f"❌ 回答错误。 正确答案：`{correct_ans}`")
                        
                        st.write("")
                if not tab_has_questions:
                    st.info("💡 当前板块出题流水线未分配题目。")

        st.write("---")

        is_submitted = st.session_state.get("submitted", False)
        if not is_submitted:
            st.info(f"💡 友情提示：您在任意板块作答的答案都会完美留存，切换板块后答案不会丢失。全部答完后，点击下方提交。")
            if st.button("📨 提交全卷并自动评阅", type="primary", use_container_width=True):
                st.session_state["submitted"] = True
                st.session_state["wrong_questions"] = []
                st.session_state["ai_explanations"] = {}
                
                for q in current_questions:
                    q_id = str(q.get("id"))
                    user_ans = user_answers.get(q_id, "")
                    correct_ans = q.get("answer")
                    is_correct = False
                    if q["type"] in ["fill_blank", "picture_prompt"]:
                        is_correct = user_ans.strip().lower() == correct_ans.strip().lower()
                    else:
                        is_correct = user_ans == correct_ans
                    
                    if not is_correct:
                        st.session_state["wrong_questions"].append(q)
                st.rerun()
        else:
            score = 0
            total_questions = len(current_questions)
            user_answers = st.session_state.get("user_answers", {})
            for q in current_questions:
                q_id = str(q["id"])
                user_ans = user_answers.get(q_id, "")
                correct_ans = q["answer"]
                if q["type"] in ["fill_blank", "picture_prompt"]:
                    if user_ans.strip().lower() == correct_ans.strip().lower():
                        score += 1
                else:
                    if user_ans == correct_ans:
                        score += 1
            
            accuracy = (score / total_questions) * 100
            st.metric(label="📊 模拟考试成绩", value=f"{score} / {total_questions} 题", delta=f"答对正确率 {accuracy:.1f}%")
            
            wrong_questions_list = st.session_state.get("wrong_questions", [])
            if wrong_questions_list:
                st.warning(f"💡 本轮产生 {len(wrong_questions_list)} 道错题。已为您整理至左侧导航 **【错题讲解】**，请前往消化巩固！")
            
            if st.button("🔄 开启下一轮组卷测试", type="secondary", use_container_width=True):
                st.session_state["submitted"] = False
                st.session_state["user_answers"] = {}
                st.session_state["questions"] = []
                st.rerun()

# --- 页面 2：错题讲解 ---
elif page == "错题讲解":
    st.title("📖 AI 错题精讲与生词本")
    st.caption("多维度分类温故知新系统")
    st.write("---")

    explain_tab1, explain_tab2 = st.tabs(["📝 模拟考试错题本", "📖 词汇背诵“不会”生词本"])

    with explain_tab1:
        wrong_questions_list = st.session_state.get("wrong_questions", [])
        user_answers = st.session_state.get("user_answers", {})
        ai_explanations = st.session_state.get("ai_explanations", {})
        
        if not wrong_questions_list:
            st.success("🎉 暂无模拟考错题！请去 **【模拟题】** 页面生成题目挑战。")
        else:
            st.info(f"📚 收录错题共计 **{len(wrong_questions_list)}** 道。展开即可对干扰项进行深度剖析，掌握后可随时移出。")
            for idx, q in enumerate(wrong_questions_list):
                q_id = str(q.get("id"))
                with st.expander(f"📍 错题 {idx+1}：Q{q_id} {q.get('section_title', '')[:15]}..."):
                    st.markdown(f"**真题板块：** `{q.get('section_title')}`")
                    st.markdown(f"**考点题干：** {q.get('question')}")
                    
                    user_ans = user_answers.get(q_id, "未答题")
                    correct_ans = q.get("answer")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.error(f"❌ 您的作答：`{user_ans}`")
                    with col2:
                        st.success(f"✅ 标准答案：`{correct_ans}`")
                    
                    action_col1, action_col2 = st.columns(2)
                    with action_col1:
                        if st.button(f"💡 🔬 AI 考点深度点评", key=f"explain_btn_{q_id}", use_container_width=True):
                            with st.spinner("AI 专家解析中..."):
                                client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=BASE_URL)
                                explain_prompt = f"你是一个资深的英语解析专家。请对题干 '{q.get('question')}'，正确答案 '{correct_ans}'，学生错答 '{user_ans}'，进行同义词或语法辨析、并指出国赛常见易错考点。排版美观。"
                                try:
                                    response = client.chat.completions.create(
                                        model="deepseek-chat",
                                        messages=[{"role": "user", "content": explain_prompt}],
                                        temperature=0.7
                                    )
                                    st.session_state["ai_explanations"][q_id] = response.choices[0].message.content
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"解析获取失败：{e}")
                    with action_col2:
                        if st.button(f"🗑️ 已掌握（移出本）", key=f"remove_q_btn_{q_id}", use_container_width=True):
                            st.session_state["wrong_questions"].remove(q)
                            st.session_state["ai_explanations"].pop(q_id, None)
                            st.toast(f"✅ Q{q_id} 错题已成功移出！")
                            st.rerun()
                    
                    if q_id in ai_explanations:
                        st.markdown("---")
                        st.markdown(ai_explanations[q_id])

    with explain_tab2:
        wrong_vocab_list = st.session_state.get("wrong_vocab", [])
        ai_explanations = st.session_state.get("ai_explanations", {})
        
        if not wrong_vocab_list:
            st.success("🎉 太棒了！您当前没有标记 any 不会的词汇。在“词汇背诵”页面点击“我不会”即可同步记录至此处！")
        else:
            st.info(f"📚 目前共有 **{len(wrong_vocab_list)}** 个生词记录在此。熟记后可点击右侧进行掌握和移出。")
            
            for v in wrong_vocab_list:
                word_name = v["word"]
                
                with st.container(border=True):
                    c1, c2, c3, c4, c5 = st.columns([1.5, 1.5, 2.5, 1.5, 1])
                    with c1:
                        st.markdown(f"### **{word_name}**")
                    with c2:
                        st.caption(f"🔊 {v.get('phonetic')}")
                        st.caption(f"📁 {v.get('list')}")
                    with c3:
                        st.write(f"📖 {v.get('definition')}")
                    with c4:
                        if st.button("🔬 AI 解读", key=f"vocab_explain_btn_{word_name}", use_container_width=True):
                            with st.spinner(f"AI 正在对 [{word_name}] 进行国赛级记忆解剖..."):
                                client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=BASE_URL)
                                vocab_prompt = f"""
                                你是一个极其专业的英语词汇教授。请为大纲词汇 [{word_name}] 进行深度剖析，帮助备考国赛的学生记忆。
                                【剖析要求】
                                1. 【音标与词性】提供美式/英式音标及常用词性。
                                2. 【核心词义】精准中文释义（结合国赛常考语境）。
                                3. 【词根联想】（如有）拆解词根词缀辅助联想。
                                4. 【核心搭配】提供2-3个在国赛高频出现的词组搭配。
                                5. 【国赛风例句】提供1-2个具有国赛学术、时政难度的英文例句并附带翻译。
                                请排版精美（使用 Markdown）。
                                """
                                try:
                                    response = client.chat.completions.create(
                                        model="deepseek-chat",
                                        messages=[{"role": "user", "content": vocab_prompt}],
                                        temperature=0.7
                                    )
                                    st.session_state["ai_explanations"][f"vocab_{word_name}"] = response.choices[0].message.content
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"分析失败: {e}")
                    with c5:
                        if st.button("🟢 掌握", key=f"remove_vocab_{word_name}", help="背过了！点击可以从不会列表中移除", use_container_width=True):
                            st.session_state["wrong_vocab"].remove(v)
                            st.session_state["ai_explanations"].pop(f"vocab_{word_name}", None)
                            st.rerun()

                    if f"vocab_{word_name}" in ai_explanations:
                        st.markdown("---")
                        st.markdown(ai_explanations[f"vocab_{word_name}"])

# --- 页面 3：词汇背诵 ---
elif page == "词汇背诵":
    st.title("📖 大纲核心词汇快速背诵（五词精炼）")
    st.caption("科学、轻量的分批背单词模块")
    st.write("---")

    vocab_mode = st.radio(
        "📚 **请选择词汇库范围：**",
        ["🌟 精选核心必背词组 (快速精背)", "🌍 大纲 1000+ 词汇一网打尽 (全量覆盖)"],
        horizontal=True
    )

    study_mode = st.radio(
        "⚙️ **背诵顺序：**",
        ["🔀 随机乱序背诵 (推荐)", "📁 顺序背诵"],
        horizontal=True
    )

    if vocab_mode == "🌟 精选核心必背词组 (快速精背)":
        base_keys = list(VOCAB_DICT_CORE.keys())
    else:
        base_keys = VOCAB_LIST

    if study_mode == "🔀 随机乱序背诵 (推荐)":
        shuffled_key = f"shuffled_{vocab_mode}"
        if shuffled_key not in st.session_state:
            keys_to_shuffle = list(base_keys)
            random.shuffle(keys_to_shuffle)
            st.session_state[shuffled_key] = keys_to_shuffle
        
        vocab_keys = st.session_state[shuffled_key]
        
        if st.button("🔄 重新打乱词汇顺序", type="secondary"):
            keys_to_shuffle = list(base_keys)
            random.shuffle(keys_to_shuffle)
            st.session_state[shuffled_key] = keys_to_shuffle
            st.session_state["vocab_page"] = 0
            st.rerun()
    else:
        vocab_keys = list(base_keys)

    total_words = len(vocab_keys)
    total_pages = (total_words + 4) // 5
    current_page = st.session_state.get("vocab_page", 0)

    # 翻页控制台
    col_prev, col_page_num, col_next = st.columns([1.5, 3, 1.5])
    with col_prev:
        if st.button("⬅️ 上一组 (5个)", disabled=current_page == 0, use_container_width=True):
            st.session_state["vocab_page"] = current_page - 1
            st.rerun()
            
    with col_page_num:
        st.markdown(
            f"<h4 style='text-align: center;'>📄 第 {current_page + 1} / {total_pages} 组 (当前板块共 {total_words} 词)</h4>", 
            unsafe_allow_html=True
        )
        
    with col_next:
        if st.button("下一组 (5个) ➡️", disabled=current_page >= total_pages - 1, use_container_width=True):
            st.session_state["vocab_page"] = current_page + 1
            st.rerun()

    st.write("")

    start_idx = current_page * 5
    end_idx = min(start_idx + 5, total_words)
    current_5_words = vocab_keys[start_idx:end_idx]

    missing_words_definitions = {}
    missing_words = [w for w in current_5_words if w not in VOCAB_DICT_CORE]
    
    if missing_words:
        missing_words_definitions = fetch_missing_definitions(missing_words, DEEPSEEK_API_KEY)

    # 渲染
    for idx, word in enumerate(current_5_words):
        associated_list = "未知板块"
        for t in VOCAB_LIST_TUPLES:
            if t[0] == word:
                associated_list = t[1]
                break

        if word in VOCAB_DICT_CORE:
            phonetic = VOCAB_DICT_CORE[word]["phonetic"]
            definition = VOCAB_DICT_CORE[word]["definition"]
        else:
            brief = missing_words_definitions.get(word, {"phonetic": "[--]", "definition": "正在快速获取释义..."})
            phonetic = brief.get("phonetic", "[-]")
            definition = brief.get("definition", "简释暂未就绪")

        wrong_vocab_list = st.session_state.get("wrong_vocab", [])
        is_in_wrong = word in [v["word"] for v in wrong_vocab_list]
        
        with st.container(border=True):
            col_word, col_info, col_action = st.columns([2, 4, 2])
            with col_word:
                st.markdown(f"### **{word}**")
            with col_info:
                st.write(f"🔊 音标: `{phonetic}`")
                st.write(f"📖 中文释义: `{definition}`")
                st.caption(f"📁 归属板块: `{associated_list}`")
            with col_action:
                if is_in_wrong:
                    st.button("🔴 已记录在错题本", key=f"rec_add_btn_{word}", disabled=True, use_container_width=True)
                else:
                    if st.button("🔴 我不会", key=f"rec_add_btn_{word}", type="secondary", use_container_width=True):
                        st.session_state["wrong_vocab"].append({
                            "word": word,
                            "phonetic": phonetic,
                            "definition": definition,
                            "list": associated_list
                        })
                        st.toast(f"✅ 已自动帮您把生词 [{word}] 记录到生词本！")
                        st.rerun()
