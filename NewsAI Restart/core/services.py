import json
import re
import requests
import importlib.util
import os
import tempfile
from pathlib import Path
from typing import List, Dict, Any
from urllib.parse import urlparse, urlunparse
from groq import Groq
from django.conf import settings
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
SCRAPEGRAPH_API_KEY = os.getenv("SCRAPEGRAPH_API_KEY")
GROQ_MODEL_LLM = os.getenv("GROQ_MODEL_LLM")
GROQ_MODEL_FILTER = os.getenv("GROQ_MODEL_FILTER")
HEADERS = {"User-Agent": "NewsAI Sandbox"}

PROMPT_TEMPLATE_TEXT = r'''
Adesso ti darò uno script didattico come esempio di riferimento.
Dopodiché ti fornirò un file JSON contenente delle informazioni estratte dal sito bersaglio.

Tu devi creare uno script in Python che estragga i contenuti principali dal sito indicato e generi dinamicamente un feed RSS con il contenuto completo degli articoli.

Regole importantissime da rispettare:

Rispondi ESCLUSIVAMENTE con il codice, non aggiungere nessun altro tipo di commento o testo introduttivo né conclusivo.

Non fare alcun hard-coding del JSON che riceverai. Quel JSON serve solo come contesto per capire come è strutturato il sito.

Lo script deve essere generale (per il sito indicato), e NON deve contenere titoli/link hardcodati.

Racchiudi il codice che fornirai fra due marcatori speciali esattamente così:


||INIZIO CODICE||
(il tuo codice qui)
||FINE CODICE||
🔵 Script di riferimento completo (da usare come esempio):

import re, time, requests, xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from dateutil import parser as dt
from datetime import datetime
from urllib.parse import urljoin, urlparse

SOURCE_URL = "https://ai.meta.com/blog/"
BASE = "{uri.scheme}://{uri.netloc}".format(uri=urlparse(SOURCE_URL))
HEADERS = {"User-Agent": "Mozilla/5.0 (AI Feed Generator)"}

def fetch(url):
    """Scarica una pagina con retry minimo."""
    for _ in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=10)
            r.raise_for_status()
            return r.text
        except Exception as e:
            print(f"⚠️  Retry {url}: {e}")
            time.sleep(2)
    return ""

def collect_article_links(html):
    """Raccoglie tutti i link /blog/... che puntano a pagine articolo"""
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        full = urljoin(SOURCE_URL, href)
        if re.match(r"^https://ai\.meta\.com/blog/[\w\-]+/?$", full) \
           and full.rstrip("/") != SOURCE_URL.rstrip("/"):
            links.add(full)
    return sorted(links)

def parse_article(url):
    """Estrae titolo, data e contenuto completo dal singolo articolo"""
    html = fetch(url)
    soup = BeautifulSoup(html, "html.parser")

    # titolo: og:title → fallback <h1>
    title = (soup.find("meta", property="og:title") or {}).get("content")
    if not title:
        h1 = soup.find("h1")
        title = h1.get_text(" ", strip=True) if h1 else url

    # data pubblicazione
    date_str = (soup.find("meta", property="article:published_time") or
                soup.find("meta", property="og:published_time") or {}).get("content")
    if not date_str:
        t = soup.find("time")
        date_str = t.get("datetime") or t.get_text(" ", strip=True) if t else ""

    try:
        pub_date = dt.parse(date_str)
    except Exception:
        pub_date = datetime.utcnow()

    # contenuto completo (da tag article/main)
    article_tag = soup.find("article") or soup.find("main")
    text_parts = []
    if article_tag:
        for tag in article_tag.find_all(["p", "h2", "li"]):
            txt = tag.get_text(" ", strip=True)
            if txt:
                text_parts.append(txt)
    full_text = "\n\n".join(text_parts).strip()

    if not full_text:
        full_text = (soup.find("meta", attrs={"name": "description"}) or {}).get("content", "")

    return {
        "title": title,
        "link": url,
        "pubDate": pub_date,
        "content": full_text
    }

def build_feed(items, feed_title="Meta AI Blog – Full Content Feed"):
    rss = ET.Element("rss", version="2.0")
    chan = ET.SubElement(rss, "channel")
    ET.SubElement(chan, "title").text = feed_title
    ET.SubElement(chan, "link").text = SOURCE_URL
    ET.SubElement(chan, "description").text = "Feed completo generato automaticamente"
    ET.SubElement(chan, "lastBuildDate").text = \
        datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT")

    for art in items:
        itm = ET.SubElement(chan, "item")
        ET.SubElement(itm, "title").text = art["title"]
        ET.SubElement(itm, "link").text = art["link"]
        ET.SubElement(itm, "guid").text = art["link"]
        ET.SubElement(itm, "pubDate").text = \
            art["pubDate"].strftime("%a, %d %b %Y %H:%M:%S GMT")
        desc = ET.SubElement(itm, "description")
        desc.text = f"<![CDATA[{art['content']}]]>"

    ET.ElementTree(rss).write(
        "meta_ai_full_feed.xml", encoding="utf-8", xml_declaration=True)
    print("✅ Feed scritto in meta_ai_full_feed.xml")

# --------- MAIN -------------
print("📥 Scarico homepage...")
home_html = fetch(SOURCE_URL)

print("🔗 Estraggo link articoli...")
links = collect_article_links(home_html)
print(f"👉 Trovati {len(links)} link")

print("📰 Estraggo contenuti articoli...")
articles = [parse_article(u) for u in links]

# Ordina per data decrescente e tieni ultimi 20
articles.sort(key=lambda x: x["pubDate"], reverse=True)
articles = articles[:20]

print(f"🏁 Costruisco feed con {len(articles)} articoli")
build_feed(articles)
🟢 Regole speciali per il tuo script (leggi attentamente!):
collect_article_links:
raccogli link delle pagine che contengono articoli effettivi, escludendo categoricamente link contenenti /category/, /tag/, /archive, pagine vuote o di navigazione generica.

parse_article:
deve restituire sempre il contenuto completo (estrai tutti i paragrafi, eventuali sottotitoli e liste puntate all'interno di <article> o <main>).

RSS:
il contenuto completo deve essere inserito nell'elemento <description> del feed RSS e racchiuso in tag <![CDATA[ … ]]>.

Nome file RSS prodotto:
usa il formato <dominio>_full_feed.xml (ad esempio, per example.com sarà example_com_full_feed.xml).

🔴 Ora, utilizzando le istruzioni appena date e prendendo ispirazione dallo script di riferimento, genera lo script completo e pronto all'uso, basandoti esclusivamente sulle informazioni che trovi nel JSON seguente:

[JSON_SCRAPEGRAPH]
Il sito target per lo script che scriverai è il seguente:


[LINK_DEL_SITO]
Ricorda:

NESSUN HARDCODING DI ARTICOLI O LINK SPECIFICI.

Nel codice che produrrai, gestisci sempre il caso in cui il fetch di un URL fallisca (ad esempio, per errore 404 o timeout) evitando il parsing di contenuto vuoto, e assicurati di normalizzare sempre la data di pubblicazione (pubDate) degli articoli rendendola coerente, in modo da evitare eccezioni durante l'ordinamento.

Usa i marcatori:


||INIZIO CODICE||
(il tuo codice)
||FINE CODICE||
Rispondi ESCLUSIVAMENTE con il codice richiesto.



IMPORTANTE:
Prima di ordinare gli articoli per data di pubblicazione, assicurati che tutti i valori pubDate siano oggetti datetime offset-aware (cioè con tzinfo impostato, idealmente UTC). Se trovi un oggetto datetime senza tzinfo, aggiungi tzinfo=timezone.utc prima dell'ordinamento.
Così eviti qualsiasi errore di confronto tra datetimes con o senza offset.
'''

SCRAPEGRAPH_PROMPT = """
Sei un estrattore di contenuti pubblicabili in feed RSS da qualsiasi sito.

Per il sito fornito, estrai una lista di contenuti principali pubblicati, ovvero:
- Articoli, post o aggiornamenti informativi
- Nuove repository o progetti
- Dataset o risorse rilasciate
- Comunicazioni ufficiali di rilascio o annuncio

Ignora:
- Link ai profili di persone o team
- Pagine di navigazione, categorie, tags, menu, about, careers
- Documentazione tecnica se non è un annuncio di novità
- Iscrizioni a newsletter o landing page promozionali
- Link generici senza contenuto informativo pubblicabile

Per ogni contenuto estratto fornisci i seguenti campi in JSON:

- "title": Il titolo o testo cliccabile visibile.
- "link": L'URL assoluto del contenuto.
- "selector": Il CSS selector preciso per selezionare il link.
- "context": Qualsiasi testo vicino che fornisca data, descrizione o contesto.
- "type": Una delle seguenti categorie:
   - "article"
   - "project"
   - "repository"
   - "dataset"
   - "announcement"
   - "release"
   - "other"
- "is_probably_content": true se pensi che sia un contenuto informativo da feed, false se pensi che sia rumore o navigazione.

ATTENZIONE:
- Non limitarti al "blog", considera qualsiasi sezione della pagina.
- Se il sito non ha articoli ma solo progetti o repo, estrai quelli.
- Se trovi duplicati (stesso link), includi solo il primo.

Output richiesto: JSON strutturato con lista di contenuti.
"""

def fetch(url, t=20):
    try:
        return requests.get(url, headers=HEADERS, timeout=t).text
    except:
        return ""

def scrapegraph_extract(url: str) -> List[Dict[str, Any]]:
    res = requests.post(
        "https://api.scrapegraphai.com/v1/smartscraper",
        headers={"Content-Type": "application/json", "SGAI-APIKEY": SCRAPEGRAPH_API_KEY},
        json={"website_url": url, "user_prompt": SCRAPEGRAPH_PROMPT, "max_scroll": 3},
        timeout=90,
    )
    res.raise_for_status()
    data = res.json()

    def _find(node):
        if isinstance(node, list) and all(isinstance(e, dict) for e in node):
            return node
        if isinstance(node, dict):
            for value in node.values():
                found = _find(value)
                if found:
                    return found
        return []

    return _find(data)

def generate_feed_script_code(url):
    sg = scrapegraph_extract(url)
    prompt = PROMPT_TEMPLATE_TEXT.replace("[LINK_DEL_SITO]", url).replace(
        "[JSON_SCRAPEGRAPH]", json.dumps(sg, indent=2, ensure_ascii=False)
    )
    client = Groq(api_key=GROQ_API_KEY)
    code_raw = (
        client.chat.completions.create(
            model=GROQ_MODEL_LLM,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=2048,
        )
        .choices[0]
        .message.content
    )
    m = re.search(r"\|\|INIZIO CODICE\|\|(.*?)\|\|FINE CODICE\|\|", code_raw, re.DOTALL)
    code = m.group(1) if m else ""
    return code.replace("```python", "").replace("```", "")

def run_feed_script(script_code, url):
    logs = []
    def log(msg):
        logs.append(str(msg))

    # Create a temporary file to execute the script
    with tempfile.NamedTemporaryFile(mode='w+', suffix='.py', delete=False, encoding='utf-8') as tmp:
        tmp.write(script_code)
        tmp_path = tmp.name

    try:
        spec = importlib.util.spec_from_file_location("dynamic_feed", tmp_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        log("Module loaded.")
        
        html = fetch(url)
        log(f"Fetched HTML ({len(html)} chars).")
        
        if not html:
             log("Error: Empty HTML fetched.")
             return [], logs

        if not hasattr(mod, 'collect_article_links'):
            log("Error: Function 'collect_article_links' not found in script.")
            return [], logs

        links = mod.collect_article_links(html)
        log(f"Collected {len(links)} links.")
        
        articles = []
        for i, u in enumerate(links):
            try:
                art = mod.parse_article(u)
                if art:
                    articles.append(art)
            except Exception as e:
                log(f"Error parsing {u}: {e}")
                
        log(f"Parsed {len(articles)} valid articles.")
        return sorted(articles, key=lambda x: str(x.get("pubDate") or ""), reverse=True), logs
        
    except Exception as e:
        log(f"Error executing feed script for {url}: {e}")
        import traceback
        log(traceback.format_exc())
        return [], logs
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

def groq_filter_prompt(interesse, esclusioni, articoli):
    blocchi = []
    for a in articoli:
        cont = str(a.get("content", ""))[:400]
        blocchi.append(f'- Titolo: {a.get("title")}\n  Link: {a.get("link")}\n  Contenuto: {cont}')
    
    esclusioni_str = ", ".join(esclusioni) if esclusioni else "Nessuna"
    
    return f"""
Sei un assistente per il filtraggio di notizie. Valuta gli articoli forniti secondo il profilo dell'utente.
PROFILO UTENTE (Interesse principale):
{interesse}
ESCLUSIONI (Argomenti da ignorare):
{", ".join(esclusioni)}
ISTRUZIONI:
1. Per ogni articolo, valuta la sua pertinenza rispetto al PROFILO UTENTE.
2. Assegna un punteggio da 1 (non pertinente) a 10 (molto pertinente).
3. Fornisci una motivazione chiara e concisa.
4. Rispondi in italiano. La tua risposta DEVE essere una lista JSON valida.
5. NON aggiungere testo prima o dopo la lista. Restituisci SOLO la lista JSON.
FORMATO JSON RICHIESTO:
[{{"titolo_articolo": "...", "link": "...", "punteggio_pertinenza": 8, "motivazione": "..."}}]

ARTICOLI DA VALUTARE:
{chr(10).join(blocchi)}
""".strip()

def extract_json_from_llm(text: str):
    codeblock = re.search(r"```(?:json)?(.*?)```", text, re.DOTALL)
    if codeblock:
        candidate = codeblock.group(1).strip()
    else:
        idx = text.find("[")
        candidate = text[idx:] if idx != -1 else text
    return json.loads(candidate)

def filter_with_groq(articoli, interesse, esclusioni):
    prompt = groq_filter_prompt(interesse, esclusioni, articoli)
    
    try:
        client = Groq(api_key=GROQ_API_KEY)
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model=GROQ_MODEL_FILTER,
            temperature=0.0,
        )
        
        response_content = chat_completion.choices[0].message.content
        data = extract_json_from_llm(response_content)
        
        # Map results by link
        results = {}
        for item in data:
            link = item.get("link")
            score = item.get("punteggio_pertinenza", 0)
            reason = item.get("motivazione", "")
            if link:
                results[link] = (score, reason)
                
        # Also try to map by title if link is missing or modified (fallback)
        if not results:
            for item in data:
                title = item.get("titolo_articolo")
                score = item.get("punteggio_pertinenza", 0)
                reason = item.get("motivazione", "")
                # Find matching article by title
                for art in articoli:
                    if art.get("title") == title:
                        results[art.get("link")] = (score, reason)
                        break
                        
        return results
        
    except Exception as e:
        print(f"Error calling Groq: {e}")
        return {}

def process_source(source):
    """
    Process a single source: generate script if needed, scrape, and filter articles.
    Returns a dict with results.
    """
    from core.models import Article, Pertinence, Interest
    
    logs = []
    def log(msg):
        print(msg)
        logs.append(msg)

    results = {
        "source": source.slug,
        "status": "success",
        "new_articles": 0,
        "errors": [],
        "logs": logs
    }
    
    log(f"Processing source: {source.url}")

    # ... (previous code) ...
    
    # Helper to save status before returning
    def save_and_return(res):
        from django.utils import timezone
        source.last_scraped_at = timezone.now()
        source.last_scrape_log = "\n".join(logs)
        source.save()
        return res

    # 1. Generate script if missing
    if not source.script_code:
        log("Script code missing. Generating...")
        try:
            code = generate_feed_script_code(source.url)
            source.script_code = code
            source.save()
            log("Script generated and saved.")
        except Exception as e:
            results["status"] = "error"
            msg = f"Error generating script: {str(e)}"
            log(msg)
            results["errors"].append(msg)
            return save_and_return(results)

    # 2. Run script
    log("Running feed script...")
    try:
        articles_data, script_logs = run_feed_script(source.script_code, source.url)
        logs.extend(script_logs)
        log(f"Script returned {len(articles_data)} raw articles.")
    except Exception as e:
        results["status"] = "error"
        msg = f"Error running script: {str(e)}"
        log(msg)
        results["errors"].append(msg)
        return save_and_return(results)

    # 3. Filter articles to process (process all, check pertinence later)
    articles_to_process = articles_data
    
    log(f"Processing {len(articles_to_process)} articles.")
    
    if not articles_to_process:
        log("No articles to process.")
        return save_and_return(results)

    # 4. Get interests
    interests = Interest.objects.filter(user=source.user)
    if not interests.exists():
        msg = "No interests defined for user."
        log(msg)
        results["errors"].append(msg)
        return save_and_return(results)
    
    log(f"Evaluating against {interests.count()} interests.")

    # 5. Save and Evaluate
    saved_count = 0
    evaluated_count = 0
    
    for art in articles_to_process:
        # Create or get article
        article, created = Article.objects.get_or_create(
            source=source,
            link=art['link'],
            defaults={
                'user': source.user,
                'title': art.get('title', 'No Title'),
                'content': art.get('content', '') or art.get('summary', ''),
                'pub_date': None,
                'visibility': "public"
            }
        )
        
        if created:
            saved_count += 1
            log(f"Saved new article: {article.title[:30]}...")
        else:
            # log(f"Article already exists: {article.title[:30]}...")
            pass
        
        # Evaluate against interests
        for interest in interests:
            # Check if already evaluated
            if Pertinence.objects.filter(article=article, interest=interest).exists():
                continue

            try:
                log(f"  Filtering with Groq for interest: {interest.name}")
                scores = filter_with_groq([art], interest.description, interest.get_exclusions_list())
                score_data = scores.get(art['link'], (0, ""))
                
                Pertinence.objects.create(
                    article=article,
                    interest=interest,
                    score=score_data[0],
                    reason=score_data[1]
                )
                log(f"    Score: {score_data[0]}")
                evaluated_count += 1
            except Exception as e:
                msg = f"    Error evaluating interest {interest.name}: {str(e)}"
                log(msg)
                continue
            
    results["new_articles"] = saved_count
    log(f"Process complete. Saved {saved_count} new articles. Evaluated {evaluated_count} pertinence records.")
    
    return save_and_return(results)
