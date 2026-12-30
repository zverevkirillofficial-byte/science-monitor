import os
import json
import re
import time
from datetime import datetime, timezone, timedelta
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
PROXYAPI_URL = "https://api.proxyapi.ru/openai/v1/chat/completions"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7"
}

SOURCES = [
    {"name": "Конференции.ру (Педагогика)", "category": "Агрегаторы", "url": "https://konferencii.ru/rubric/pedagogika"},
    {"name": "Конференции.ру (Социология)", "category": "Агрегаторы", "url": "https://konferencii.ru/rubric/sociologiya"},
    {"name": "Конференции.ру (Информатика и ИИ)", "category": "Агрегаторы", "url": "https://konferencii.ru/rubric/informatika"},
    {"name": "Ломоносов МГУ", "category": "Агрегаторы", "url": "https://lomonosov-msu.ru/rus/event/request/"},
    {"name": "Информио", "category": "Агрегаторы", "url": "https://www.informio.ru/conferences"},
    {"name": "Наука и образование он-лайн", "category": "Агрегаторы", "url": "https://eee-science.ru/konferencii/"},
    {"name": "Академия Естествознания", "category": "Агрегаторы", "url": "https://science-education.ru/ru/conference"},
    {"name": "УрФУ (Наука и конференции)", "category": "Вузы", "url": "https://urfu.ru/ru/science/conferences/"},
    {"name": "ИФКСиМП УрФУ", "category": "Вузы", "url": "https://ifksimp.urfu.ru/ru/science/"},
    {"name": "МГУ им. М.В. Ломоносова", "category": "Вузы", "url": "https://www.msu.ru/science/"},
    {"name": "СПбГУ (Мероприятия)", "category": "Вузы", "url": "https://events.spbu.ru/"},
    {"name": "НИУ ВШЭ (Конференции)", "category": "Вузы", "url": "https://www.hse.ru/science/conferences/"},
    {"name": "РАНХиГС (Наука)", "category": "Вузы", "url": "https://www.ranepa.ru/nauka/"},
    {"name": "МПГУ (Конференции)", "category": "Вузы", "url": "https://mpgu.su/nauka/konferencii/"},
    {"name": "РГПУ им. А.И. Герцена", "category": "Вузы", "url": "https://www.herzen.spb.ru/science/"},
    {"name": "СурГПУ (Конференции)", "category": "Вузы", "url": "https://www.surgpu.ru/nauka/konferencii/"},
    {"name": "КФУ (Научные мероприятия)", "category": "Вузы", "url": "https://kpfu.ru/science/conferences"},
    {"name": "ТГУ (Конференции)", "category": "Вузы", "url": "https://www.tsu.ru/science/conferences/"},
    {"name": "ЮФУ (Наука)", "category": "Вузы", "url": "https://sfedu.ru/www/stat_pages22.show?p=NCN/N12142/P"},
    {"name": "УрГПУ (Наука)", "category": "Вузы", "url": "https://uspu.ru/science/"},
    {"name": "РГСУ (Научные мероприятия)", "category": "Вузы", "url": "https://rgsu.net/science/"},
    {"name": "Аграрное образование и наука", "category": "Журналы РИНЦ/ВАК", "url": "https://agronauka.urgau.ru/"},
    {"name": "Педагогическое образование в России", "category": "Журналы РИНЦ/ВАК", "url": "https://pedobrazovanie.ru/"},
    {"name": "Известия УрФУ (Сер. 1)", "category": "Журналы РИНЦ/ВАК", "url": "https://journals.urfu.ru/index.php/Izvestia1"},
    {"name": "Вопросы образования (ВШЭ)", "category": "Журналы РИНЦ/ВАК", "url": "https://vo.hse.ru/"},
    {"name": "Высшее образование в России", "category": "Журналы РИНЦ/ВАК", "url": "https://vovr.elpub.ru/jour"},
    {"name": "Образование и наука", "category": "Журналы РИНЦ/ВАК", "url": "https://www.edscience.ru/jour"},
    {"name": "Мир науки. Педагогика и психология", "category": "Журналы РИНЦ/ВАК", "url": "https://mir-nauki.com/"},
    {"name": "Мир науки. Социология, филология, культурология", "category": "Журналы РИНЦ/ВАК", "url": "https://sfk-mn.ru/"},
    {"name": "Цифровая социология", "category": "Журналы РИНЦ/ВАК", "url": "https://digitalsociology.guu.ru/jour"},
    {"name": "Социологические исследования (СОЦИС)", "category": "Журналы РИНЦ/ВАК", "url": "https://www.isras.ru/socis.html"},
    {"name": "Мониторинг общественного мнения", "category": "Журналы РИНЦ/ВАК", "url": "https://monitoringjournal.ru/index.php/monitoring"},
    {"name": "Вестник МГУ. Социология и политология", "category": "Журналы РИНЦ/ВАК", "url": "https://vestnik.socio.msu.ru/jour"},
    {"name": "Информатика и образование", "category": "Журналы РИНЦ/ВАК", "url": "https://info.infojournal.ru/jour"},
    {"name": "Открытое образование", "category": "Журналы РИНЦ/ВАК", "url": "https://openedu.rea.ru/jour"},
    {"name": "Психолого-педагогические исследования", "category": "Журналы РИНЦ/ВАК", "url": "https://psyjournals.ru/journals/psyedu"},
    {"name": "Перспективы науки и образования", "category": "Журналы РИНЦ/ВАК", "url": "https://pnojournal.wordpress.com/"},
    {"name": "Вестник СурГПУ", "category": "Журналы РИНЦ/ВАК", "url": "https://vestnik.surgpu.ru/"},
    {"name": "Молодой учёный (Спецвыпуски)", "category": "Журналы РИНЦ/ВАК", "url": "https://moluch.ru/"},
    {"name": "Росмолодёжь.События", "category": "Гранты и форумы", "url": "https://events.myrosmol.ru/"},
    {"name": "Твой Ход", "category": "Гранты и форумы", "url": "https://tvoyhod.online/"},
    {"name": "Россия — страна возможностей", "category": "Гранты и форумы", "url": "https://rsv.ru/"},
    {"name": "Движение Первых (Проекты)", "category": "Гранты и форумы", "url": "https://будьвдвижении.рф/"},
    {"name": "Наука.рф (Мероприятия)", "category": "Гранты и форумы", "url": "https://xn--80aa3ak5a.xn--p1ai/events/"},
    {"name": "Я — профессионал", "category": "Гранты и форумы", "url": "https://yandex.ru/profi/"},
    {"name": "ТГ: Конференции и гранты", "category": "Телеграм-каналы", "url": "https://t.me/s/konf_grant"},
    {"name": "ТГ: Научные конференции РФ", "category": "Телеграм-каналы", "url": "https://t.me/s/sci_conf"},
    {"name": "ТГ: Гранты и конкурсы", "category": "Телеграм-каналы", "url": "https://t.me/s/grants_ru"},
    {"name": "ТГ: Молодые учёные России", "category": "Телеграм-каналы", "url": "https://t.me/s/young_scientists_rf"},
    {"name": "ТГ: Совет молодых учёных УрФУ", "category": "Телеграм-каналы", "url": "https://t.me/s/smu_urfu"},
    {"name": "ТГ: Наука УрФУ", "category": "Телеграм-каналы", "url": "https://t.me/s/science_urfu"},
    {"name": "ТГ: Вышка для своих (Наука)", "category": "Телеграм-каналы", "url": "https://t.me/s/hse_science"},
    {"name": "ТГ: Росмолодёжь.Гранты", "category": "Телеграм-каналы", "url": "https://t.me/s/rosmolodez_grants"},
    {"name": "ТГ: Твой Ход", "category": "Телеграм-каналы", "url": "https://t.me/s/tvoyhodonline"},
    {"name": "ТГ: Педагогика и образование", "category": "Телеграм-каналы", "url": "https://t.me/s/pedagogika_nauka"},
    {"name": "ТГ: Социология и исследования", "category": "Телеграм-каналы", "url": "https://t.me/s/socio_research"},
    {"name": "ТГ: ИИ в науке и образовании", "category": "Телеграм-каналы", "url": "https://t.me/s/ai_education_ru"}
]

KEYWORDS = [
    "конференц", "журнал", "стать", "публикац", "ринц", "вак", "форум",
    "молодеж", "молодёж", "педагог", "социолог", "образован", "цифров",
    "искусственн", "интеллект", "студент", "конкурс", "грант", "сборник"
]

def scrape_telegram(source):
    items = []
    try:
        resp = requests.get(source["url"], headers=HEADERS, timeout=12)
        if resp.status_code != 200:
            return items
        soup = BeautifulSoup(resp.text, "html.parser")
        for msg in soup.select(".tgme_widget_message_wrap")[-12:]:
            text_el = msg.select_one(".tgme_widget_message_text")
            if not text_el:
                continue
            text = text_el.get_text(" ", strip=True)
            if len(text) < 40 or not any(k in text.lower() for k in KEYWORDS):
                continue
            link_el = msg.select_one("a.tgme_widget_message_date")
            post_url = link_el["href"] if link_el and link_el.has_attr("href") else source["url"]
            doc_url = ""
            for a in msg.select("a[href]"):
                href = a["href"]
                if any(ext in href.lower() for ext in [".pdf", ".doc", ".docx", ".rtf", "disk.yandex", "drive.google"]):
                    doc_url = href
                    break
            title = text[:115].strip() + ("..." if len(text) > 115 else "")
            items.append({
                "title": title,
                "source": source["name"],
                "category": source["category"],
                "url": post_url,
                "doc_url": doc_url,
                "snippet": text[:500]
            })
    except Exception:
        pass
    return items

def scrape_web(source):
    items = []
    try:
        resp = requests.get(source["url"], headers=HEADERS, timeout=12)
        if resp.status_code != 200:
            return items
        soup = BeautifulSoup(resp.text, "html.parser")
        seen_urls = set()
        for a in soup.select("a[href]"):
            text = a.get_text(" ", strip=True)
            href = a["href"].strip()
            if len(text) < 25 or len(text) > 220:
                continue
            if not any(k in text.lower() for k in KEYWORDS):
                continue
            full_url = urljoin(source["url"], href)
            if not full_url.startswith("http") or full_url in seen_urls:
                continue
            seen_urls.add(full_url)
            items.append({
                "title": text,
                "source": source["name"],
                "category": source["category"],
                "url": full_url,
                "doc_url": full_url if any(ext in full_url.lower() for ext in [".pdf", ".doc", ".docx"]) else "",
                "snippet": text
            })
            if len(items) >= 8:
                break
    except Exception:
        pass
    return items

def fallback_format(raw_items, today_str):
    formatted = []
    for idx, it in enumerate(raw_items):
        low = (it["title"] + " " + it["snippet"]).lower()
        is_free = not any(w in low for w in ["оргвзнос", "платн", "оплата публикации", "руб."])
        indexing = "ВАК" if "вак" in low else ("РИНЦ" if "ринц" in low or "журнал" in it["category"].lower() else "Сборник / РИНЦ")
        ai_policy = "Разрешён с декларацией" if any(w in low for w in ["ии", "искусственн", "цифров"]) else "Уточнить в письме"
        formatted.append({
            "id": f"item_{idx}_{int(time.time())}",
            "title": it["title"],
            "source": it["source"],
            "category": it["category"],
            "url": it["url"],
            "doc_url": it["doc_url"],
            "is_free": is_free,
            "indexing": indexing,
            "ai_policy": ai_policy,
            "deadline": "Приём открыт",
            "relevance": 85 if any(w in low for w in ["молодеж", "педагог", "социолог", "искусственн"]) else 70,
            "summary": it["snippet"][:220],
            "updated_at": today_str
        })
    return formatted

def analyze_with_proxyapi(raw_items, today_str):
    if not API_KEY or not raw_items:
        return fallback_format(raw_items, today_str)

    results = []
    batch_size = 20
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    for i in range(0, len(raw_items), batch_size):
        batch = raw_items[i:i + batch_size]
        prompt = (
            "Ты научный редактор. Проанализируй список найденных анонсов конференций, форумов и журналов. "
            "Отфильтруй навигационный мусор (например, просто 'Архив номеров', 'Контакты', 'Редколлегия'). "
            "Для каждого подходящего события верни JSON-массив объектов со строгими ключами: "
            "index (число из входного списка), title (очищенный заголовок), is_free (true если бесплатно или не указан взнос, false если платно), "
            "indexing ('ВАК', 'РИНЦ' или 'Без индексации'), ai_policy ('Разрешён' если тематика связана с ИИ/цифровизацией или лояльна, иначе 'Не указано'), "
            "deadline (срок подачи если виден в тексте, иначе 'Приём открыт'), relevance (оценка от 1 до 100 по темам: молодёжная политика, педагогика, социология, ИИ в образовании), "
            "summary (краткое описание в 1-2 предложения без двоеточий). Верни ТОЛЬКО чистый JSON-массив без markdown.\n\n"
            f"Входные данные: {json.dumps([{'index': idx, 'title': x['title'], 'source': x['source'], 'snippet': x['snippet'][:300]} for idx, x in enumerate(batch)], ensure_ascii=False)}"
        )

        payload = {
            "model": "gemini-2.5-flash",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2
        }

        try:
            r = requests.post(PROXYAPI_URL, headers=headers, json=payload, timeout=45)
            r.raise_for_status()
            content = r.json()["choices"][0]["message"]["content"].strip()
            content = re.sub(r"^```json\s*|\s*```$", "", content, flags=re.MULTILINE).strip()
            parsed = json.loads(content)
            for p in parsed:
                orig_idx = p.get("index")
                if orig_idx is not None and 0 <= orig_idx < len(batch):
                    orig = batch[orig_idx]
                    results.append({
                        "id": f"ai_{i}_{orig_idx}_{int(time.time())}",
                        "title": p.get("title", orig["title"]),
                        "source": orig["source"],
                        "category": orig["category"],
                        "url": orig["url"],
                        "doc_url": orig["doc_url"],
                        "is_free": bool(p.get("is_free", True)),
                        "indexing": p.get("indexing", "РИНЦ"),
                        "ai_policy": p.get("ai_policy", "Не указано"),
                        "deadline": p.get("deadline", "Приём открыт"),
                        "relevance": int(p.get("relevance", 75)),
                        "summary": p.get("summary", orig["snippet"][:200]),
                        "updated_at": today_str
                    })
        except Exception as e:
            print(f"Ошибка пакета {i}: {e}")
            results.extend(fallback_format(batch, today_str))
        time.sleep(1)

    return results

def main():
    yekb_tz = timezone(timedelta(hours=5))
    today_str = datetime.now(yekb_tz).strftime("%d.%m.%Y %H:%M (ЕКБ)")
    raw_items = []
    seen_titles = set()

    for src in SOURCES:
        found = scrape_telegram(src) if "t.me/s/" in src["url"] else scrape_web(src)
        for item in found:
            norm_title = re.sub(r"\W+", "", item["title"].lower())[:45]
            if norm_title and norm_title not in seen_titles:
                seen_titles.add(norm_title)
                raw_items.append(item)

    analyzed = analyze_with_proxyapi(raw_items[:120], today_str)
    analyzed.sort(key=lambda x: x.get("relevance", 0), reverse=True)

    output = {
        "last_updated": today_str,
        "total_sources": len(SOURCES),
        "total_items": len(analyzed),
        "items": analyzed
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Готово! Собрано и обработано записей: {len(analyzed)}")

if __name__ == "__main__":
    main()
