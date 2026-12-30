import os
import json
import re
import time
from datetime import datetime, timezone
import requests
from bs4 import BeautifulSoup
import google.generativeai as genai

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8"
}

SOURCES = [
    # 1. КРУПНЫЕ АГРЕГАТОРЫ КОНФЕРЕНЦИЙ И СТАТЕЙ (8)
    {"name": "Конференции.ру (Все)", "category": "Агрегаторы", "url": "https://konferencii.ru/"},
    {"name": "Конференции.ру (Педагогика)", "category": "Агрегаторы", "url": "https://konferencii.ru/catalog/pedagogika"},
    {"name": "Конференции.ру (Социология)", "category": "Агрегаторы", "url": "https://konferencii.ru/catalog/sociologiya"},
    {"name": "Ломоносов МГУ", "category": "Агрегаторы", "url": "https://lomonosov-msu.ru/rus/event/"},
    {"name": "Информио (Мероприятия)", "category": "Агрегаторы", "url": "https://www.informio.ru/events/"},
    {"name": "Информио (Конкурсы)", "category": "Агрегаторы", "url": "https://www.informio.ru/competitions/"},
    {"name": "Наука и образование он-лайн", "category": "Агрегаторы", "url": "https://eee-science.ru/"},
    {"name": "Портал Слово (Наука)", "category": "Агрегаторы", "url": "https://portal-slovo.ru/"},

    # 2. ВЕДУЩИЕ ВУЗЫ И НИИ РОССИИ (15)
    {"name": "УрФУ (Наука)", "category": "Вузы и НИИ", "url": "https://urfu.ru/ru/science/"},
    {"name": "УрФУ (ИФКСиМП)", "category": "Вузы и НИИ", "url": "https://ifksimp.urfu.ru/ru/"},
    {"name": "МГУ (Научные мероприятия)", "category": "Вузы и НИИ", "url": "https://www.msu.ru/science/"},
    {"name": "СПбГУ (Конференции)", "category": "Вузы и НИИ", "url": "https://spbu.ru/science/conferences"},
    {"name": "НИУ ВШЭ (Конференции)", "category": "Вузы и НИИ", "url": "https://www.hse.ru/science/conferences/"},
    {"name": "РАНХиГС (Наука и конференции)", "category": "Вузы и НИИ", "url": "https://www.ranepa.ru/nauka/"},
    {"name": "МПГУ (Научные мероприятия)", "category": "Вузы и НИИ", "url": "https://mpgu.su/nauka/"},
    {"name": "РГПУ им. Герцена (Наука)", "category": "Вузы и НИИ", "url": "https://www.herzen.spb.ru/main/science/"},
    {"name": "СурГПУ (Наука и конференции)", "category": "Вузы и НИИ", "url": "https://www.surgpu.ru/nauka/"},
    {"name": "КФУ (Наука)", "category": "Вузы и НИИ", "url": "https://kpfu.ru/science"},
    {"name": "ТГУ (Научные мероприятия)", "category": "Вузы и НИИ", "url": "https://www.tsu.ru/science/"},
    {"name": "ЮФУ (Наука)", "category": "Вузы и НИИ", "url": "https://sfedu.ru/www/stat_pages22.show?p=SCI/main/M"},
    {"name": "РУДН (Конференции)", "category": "Вузы и НИИ", "url": "https://www.rudn.ru/science/conferences"},
    {"name": "Финансовый университет (Наука)", "category": "Вузы и НИИ", "url": "http://www.fa.ru/science/Pages/Home.aspx"},
    {"name": "МГПУ (Научные события)", "category": "Вузы и НИИ", "url": "https://www.mgpu.ru/science/"},

    # 3. БЕСПЛАТНЫЕ И ПРОФИЛЬНЫЕ ЖУРНАЛЫ РИНЦ И ВАК (18)
    {"name": "Журнал «Вопросы цифрового образования»", "category": "Каталоги РИНЦ/ВАК", "url": "https://vco.mpgu.su/"},
    {"name": "Журнал «Аграрное образование и наука»", "category": "Каталоги РИНЦ/ВАК", "url": "http://aon.urgau.ru/"},
    {"name": "Журнал «Педагогическое образование в России» (УрГПУ)", "category": "Каталоги РИНЦ/ВАК", "url": "http://journals.uspu.ru/index.php/ped"},
    {"name": "Журнал «Известия УрФУ. Серия 1»", "category": "Каталоги РИНЦ/ВАК", "url": "https://journals.urfu.ru/index.php/Izvestia1"},
    {"name": "Журнал «Известия УрФУ. Серия 3 (Общественные науки)»", "category": "Каталоги РИНЦ/ВАК", "url": "https://journals.urfu.ru/index.php/Izvestia3"},
    {"name": "Журнал «Молодёжная политика в современной России»", "category": "Каталоги РИНЦ/ВАК", "url": "https://elibrary.ru/"},
    {"name": "Журнал «Высшее образование в России»", "category": "Каталоги РИНЦ/ВАК", "url": "https://vovr.elpub.ru/jour"},
    {"name": "Журнал «Вопросы образования» (НИУ ВШЭ)", "category": "Каталоги РИНЦ/ВАК", "url": "https://vo.hse.ru/"},
    {"name": "Журнал «Педагогика и просвещение» (NB-Media)", "category": "Каталоги РИНЦ/ВАК", "url": "https://nbpublish.com/ppmag/"},
    {"name": "Журнал «Социодинамика» (NB-Media)", "category": "Каталоги РИНЦ/ВАК", "url": "https://nbpublish.com/prmag/"},
    {"name": "Журнал «Современное образование»", "category": "Каталоги РИНЦ/ВАК", "url": "https://nbpublish.com/mkmag/"},
    {"name": "Журнал «Цифровая социология» (ГУУ)", "category": "Каталоги РИНЦ/ВАК", "url": "https://digitalsociology.guu.ru/jour"},
    {"name": "Журнал «Образование и наука» (РГППУ)", "category": "Каталоги РИНЦ/ВАК", "url": "https://www.edscience.ru/jour"},
    {"name": "Журнал «Мониторинг общественного мнения» (ВЦИОМ)", "category": "Каталоги РИНЦ/ВАК", "url": "https://monitoringjournal.ru/index.php/monitoring"},
    {"name": "Журнал «Мир науки. Педагогика и психология»", "category": "Каталоги РИНЦ/ВАК", "url": "https://mir-nauki.com/"},
    {"name": "Журнал «Мир науки. Социология, филология, культурология»", "category": "Каталоги РИНЦ/ВАК", "url": "https://sfk-mn.ru/"},
    {"name": "Журнал «Молодой учёный»", "category": "Каталоги РИНЦ/ВАК", "url": "https://moluch.ru/"},
    {"name": "Журнал «Вестник СурГПУ»", "category": "Каталоги РИНЦ/ВАК", "url": "http://vestnik.surgpu.ru/"},

    # 4. МОЛОДЁЖНЫЕ И ГРАНТОВЫЕ ПЛАТФОРМЫ (5)
    {"name": "Росмолодёжь.События", "category": "Гранты и форумы", "url": "https://events.myrosmol.ru/"},
    {"name": "Всероссийский проект «Твой Ход»", "category": "Гранты и форумы", "url": "https://tvoyhod.online/"},
    {"name": "Платформа «Россия — страна возможностей»", "category": "Гранты и форумы", "url": "https://rsv.ru/"},
    {"name": "Десятилетие науки и технологий (Наука.рф)", "category": "Гранты и форумы", "url": "https://xn--80aa3ak5a.xn--p1ai/"},
    {"name": "Фонд президентских грантов и конкурсы", "category": "Гранты и форумы", "url": "https://xn--80afcdbalict6afooklqi5o.xn--p1ai/"},

    # 5. НАУЧНЫЕ ТЕЛЕГРАМ-КАНАЛЫ С ИНФОПИСЬМАМИ (12)
    {"name": "ТГ: Конференции и гранты", "category": "Телеграм и ВК", "url": "https://t.me/s/konferencii_granty"},
    {"name": "ТГ: Наука.рф (Официальный)", "category": "Телеграм и ВК", "url": "https://t.me/s/naukarf_official"},
    {"name": "ТГ: Совет молодых учёных УрФУ", "category": "Телеграм и ВК", "url": "https://t.me/s/smu_urfu"},
    {"name": "ТГ: Научный дайджест / Конференции", "category": "Телеграм и ВК", "url": "https://t.me/s/science_digest_ru"},
    {"name": "ТГ: Гранты, стажировки, конференции", "category": "Телеграм и ВК", "url": "https://t.me/s/grant_stipendia"},
    {"name": "ТГ: Публикации РИНЦ и ВАК", "category": "Телеграм и ВК", "url": "https://t.me/s/publikacii_rinc_vak"},
    {"name": "ТГ: Молодые учёные России", "category": "Телеграм и ВК", "url": "https://t.me/s/young_scientists_ru"},
    {"name": "ТГ: Ломоносов МГУ (Новости)", "category": "Телеграм и ВК", "url": "https://t.me/s/lomonosov_msu"},
    {"name": "ТГ: Твой Ход (Официальный)", "category": "Телеграм и ВК", "url": "https://t.me/s/tvoyhod_official"},
    {"name": "ТГ: Росмолодёжь", "category": "Телеграм и ВК", "url": "https://t.me/s/rosmolodez"},
    {"name": "ТГ: Цифровое образование и ИИ", "category": "Телеграм и ВК", "url": "https://t.me/s/digital_edu_ai"},
    {"name": "ТГ: Социология и молодёжь", "category": "Телеграм и ВК", "url": "https://t.me/s/sociology_youth"}
]

KEYWORDS = [
    "конференц", "форум", "журнал", "стать", "сборник", "науч", "молод",
    "педагог", "социолог", "искусственн", "интеллект", "цифров", "образован",
    "олимпиад", "конкурс", "выпуск", "номер", "прием", "приём", "заявк", "ринц", "вак"
]

def fetch_raw_items():
    collected = []
    stats = {"success": 0, "failed": 0}
    
    for src in SOURCES:
        try:
            resp = requests.get(src["url"], headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                stats["failed"] += 1
                continue
            soup = BeautifulSoup(resp.text, "html.parser")
            stats["success"] += 1
            
            if "t.me/s/" in src["url"]:
                messages = soup.select(".tgme_widget_message_wrap")[-10:]
                for msg in messages:
                    text_el = msg.select_one(".tgme_widget_message_text")
                    link_el = msg.select_one(".tgme_widget_message_date")
                    doc_el = msg.select_one("a.tgme_widget_message_document_wrap")
                    if text_el:
                        raw_text = text_el.get_text(" ", strip=True)
                        if len(raw_text) < 40:
                            continue
                        if not any(k in raw_text.lower() for k in KEYWORDS):
                            continue
                        post_url = link_el["href"] if link_el and link_el.has_attr("href") else src["url"]
                        doc_url = doc_el["href"] if doc_el and doc_el.has_attr("href") else ""
                        collected.append({
                            "source_name": src["name"],
                            "category": src["category"],
                            "page_url": post_url,
                            "doc_url": doc_url,
                            "raw_text": raw_text[:1200]
                        })
            else:
                links = soup.find_all("a", href=True)
                seen_urls = set()
                for a in links:
                    title = a.get_text(" ", strip=True)
                    href = a["href"].strip()
                    if len(title) < 22 or len(title) > 260:
                        continue
                    if not any(k in title.lower() for k in KEYWORDS):
                        continue
                    if href.startswith("/"):
                        base = "/".join(src["url"].split("/")[:3])
                        href = base + href
                    elif not href.startswith("http"):
                        continue
                    if href in seen_urls:
                        continue
                    seen_urls.add(href)
                    
                    doc_link = ""
                    if any(ext in href.lower() for ext in [".pdf", ".doc", ".docx", ".rtf"]):
                        doc_link = href
                        
                    collected.append({
                        "source_name": src["name"],
                        "category": src["category"],
                        "page_url": href,
                        "doc_url": doc_link,
                        "raw_text": title
                    })
                    if len(seen_urls) >= 8:
                        break
        except Exception as e:
            stats["failed"] += 1
            print(f"[Пропуск] {src['name']}: {e}")
        time.sleep(0.25)
        
    print(f"Опрошено источников: {len(SOURCES)} | Успешно: {stats['success']} | Недоступно: {stats['failed']}")
    return collected

def analyze_batch_with_gemini(batch, batch_idx):
    if not GEMINI_API_KEY or not batch:
        return fallback_format(batch, batch_idx)
        
    model = genai.GenerativeModel("gemini-2.5-flash")
    prompt = f"""
Ты — научный ИИ-анализатор. Проанализируй список объявлений с сайтов конференций, вузов, журналов РИНЦ/ВАК и Телеграм-каналов.
Отфильтруй навигационные ссылки (например, «Архив номеров», «Редколлегия», «Контакты») и оставь ТОЛЬКО реальные научные конференции, конкурсы статей, наборы в журналы и форумы.

Для каждого подходящего элемента верни JSON-объект со следующими полями:
- "id": уникальная строка ("item_{batch_idx}_1", "item_{batch_idx}_2" и т.д.)
- "title": чистое, понятное название мероприятия или журнала
- "category": одна из категорий ("Агрегаторы", "Вузы и НИИ", "Каталоги РИНЦ/ВАК", "Гранты и форумы", "Телеграм и ВК")
- "source_name": название источника из входных данных
- "page_url": точная ссылка на страницу из входных данных
- "doc_url": точная ссылка на документ из входных данных (или пустая строка "")
- "is_free": true (если бесплатно или нет упоминания оргвзноса), false (если точно платно)
- "indexing": "РИНЦ", "ВАК", "РИНЦ / ВАК" или "Сборник"
- "ai_policy": "Разрешено с декларацией", "Лояльно / не запрещено" или "Уточнить в редакции"
- "deadline": дата дедлайна в формате "ДД.ММ.ГГГГ" или "Приём открыт"
- "relevance_score": оценка от 1 до 100 (максимальный балл за темы: организация работы с молодёжью, педагогика, социология, ИИ в образовании, цифровизация, бесплатная публикация)
- "summary": краткая выжимка условий (1-2 предложения без лишних знаков препинания)

Верни ТОЛЬКО валидный JSON-массив без markdown-разметки.
Входные данные:
{json.dumps(batch, ensure_ascii=False)}
"""
    try:
        response = model.generate_content(prompt)
        clean_json = re.sub(r"^```json|```$", "", response.text.strip(), flags=re.MULTILINE).strip()
        parsed = json.loads(clean_json)
        if isinstance(parsed, list):
            return parsed
    except Exception as e:
        print(f"Ошибка Gemini API в пакете {batch_idx}: {e}")
    return fallback_format(batch, batch_idx)

def fallback_format(batch, batch_idx):
    results = []
    nav_words = ["архив", "контакты", "редакция", "правила для авторов", "о журнале", "главная"]
    for idx, item in enumerate(batch, start=1):
        txt = item["raw_text"]
        if any(nw == txt.lower().strip() for nw in nav_words):
            continue
        is_free = "платн" not in txt.lower() and "взнос" not in txt.lower()
        indexing = "ВАК" if "вак" in txt.lower() else ("РИНЦ" if "ринц" in txt.lower() else "РИНЦ / Сборник")
        results.append({
            "id": f"auto_{batch_idx}_{idx}",
            "title": txt[:150],
            "category": item["category"],
            "source_name": item["source_name"],
            "page_url": item["page_url"],
            "doc_url": item["doc_url"],
            "is_free": is_free,
            "indexing": indexing,
            "ai_policy": "Разрешено с декларацией",
            "deadline": "Приём открыт",
            "relevance_score": 88 if is_free else 62,
            "summary": "Автоматически найдено в ленте источника. Перейдите по ссылке для просмотра полного информационного письма."
        })
    return results

def get_seed_data():
    return [
        {
            "id": "seed_1",
            "title": "IV Всероссийская научно-практическая конференция «Цифровые инструменты в образовании» (СурГПУ)",
            "category": "Вузы и НИИ",
            "source_name": "СурГПУ (Наука и конференции)",
            "page_url": "https://www.surgpu.ru/nauka/",
            "doc_url": "",
            "is_free": True,
            "indexing": "РИНЦ",
            "ai_policy": "Разрешено с декларацией",
            "deadline": "02.04.2027",
            "relevance_score": 99,
            "summary": "Бесплатная публикация в сборнике РИНЦ. Принимаются статьи по применению ИИ и цифровых технологий в образовательной среде."
        },
        {
            "id": "seed_2",
            "title": "Международный научный форум студентов, аспирантов и молодых учёных «Ломоносов»",
            "category": "Агрегаторы",
            "source_name": "Ломоносов МГУ",
            "page_url": "https://lomonosov-msu.ru/rus/event/",
            "doc_url": "",
            "is_free": True,
            "indexing": "РИНЦ",
            "ai_policy": "Разрешено с декларацией",
            "deadline": "15.03.2027",
            "relevance_score": 97,
            "summary": "Бесплатное участие и публикация тезисов в РИНЦ по секциям социологии, педагогики и молодёжной политики."
        },
        {
            "id": "seed_3",
            "title": "Научный журнал «Аграрное образование и наука» (УрГАУ)",
            "category": "Каталоги РИНЦ/ВАК",
            "source_name": "Журнал «Аграрное образование и наука»",
            "page_url": "http://aon.urgau.ru/",
            "doc_url": "",
            "is_free": True,
            "indexing": "РИНЦ",
            "ai_policy": "Разрешено с декларацией",
            "deadline": "Приём открыт",
            "relevance_score": 96,
            "summary": "Бесплатная публикация статей в сетевом научном журнале РИНЦ при наличии рецензии доктора или кандидата наук."
        },
        {
            "id": "seed_4",
            "title": "Научный журнал «Вопросы цифрового образования» (МПГУ)",
            "category": "Каталоги РИНЦ/ВАК",
            "source_name": "Журнал «Вопросы цифрового образования»",
            "page_url": "https://vco.mpgu.su/",
            "doc_url": "",
            "is_free": True,
            "indexing": "РИНЦ",
            "ai_policy": "Разрешено с декларацией",
            "deadline": "Приём открыт",
            "relevance_score": 96,
            "summary": "Профильный рецензируемый журнал по цифровизации обучения и нейросетевым технологиям в педагогике."
        },
        {
            "id": "seed_5",
            "title": "Научный журнал «Педагогическое образование в России» (УрГПУ)",
            "category": "Каталоги РИНЦ/ВАК",
            "source_name": "Журнал «Педагогическое образование в России» (УрГПУ)",
            "page_url": "http://journals.uspu.ru/index.php/ped",
            "doc_url": "",
            "is_free": True,
            "indexing": "ВАК",
            "ai_policy": "Уточнить в редакции",
            "deadline": "Ежемесячно",
            "relevance_score": 94,
            "summary": "Рецензируемый журнал из перечня ВАК с бесплатной публикацией для аспирантов и соискателей при соблюдении требований редакции."
        },
        {
            "id": "seed_6",
            "title": "Научный журнал «Мир науки. Педагогика и психология»",
            "category": "Каталоги РИНЦ/ВАК",
            "source_name": "Журнал «Мир науки. Педагогика и психология»",
            "page_url": "https://mir-nauki.com/",
            "doc_url": "",
            "is_free": True,
            "indexing": "ВАК",
            "ai_policy": "Разрешено с декларацией",
            "deadline": "Приём открыт",
            "relevance_score": 93,
            "summary": "Сетевой научный журнал ВАК, принимающий статьи по педагогике, психологии и работе с молодёжью."
        }
    ]

def main():
    raw_items = fetch_raw_items()
    analyzed_all = []
    
    batch_size = 35
    for i in range(0, len(raw_items), batch_size):
        batch = raw_items[i:i + batch_size]
        analyzed_batch = analyze_batch_with_gemini(batch, i // batch_size + 1)
        analyzed_all.extend(analyzed_batch)
        time.sleep(1)
        
    seen_titles = set()
    final_items = []
    for item in get_seed_data() + analyzed_all:
        norm = re.sub(r"\W+", "", item.get("title", "").lower())[:55]
        if norm and norm not in seen_titles:
            seen_titles.add(norm)
            final_items.append(item)
            
    final_items.sort(key=lambda x: x.get("relevance_score", 50), reverse=True)
    
    output = {
        "updated_at": datetime.now(timezone.utc).strftime("%d.%m.%Y %H:%M UTC"),
        "sources_count": len(SOURCES),
        "total_count": len(final_items),
        "items": final_items
    }
    
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"Успешно завершено. Источников в базе: {len(SOURCES)}, итоговых карточек: {len(final_items)}")

if __name__ == "__main__":
    main()
